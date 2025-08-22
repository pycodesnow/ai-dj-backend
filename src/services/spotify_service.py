import spotipy
from spotipy.oauth2 import SpotifyClientCredentials, SpotifyOAuth
from flask import current_app, session, request, redirect, url_for
import json
from datetime import datetime
import uuid

class SpotifyService:
    def __init__(self):
        self.client_id = None
        self.client_secret = None
        self.redirect_uri = "https://slkjyuwg.manus.space/callback"
        self.scope = "user-library-read playlist-read-private user-read-private"
        self.sp_oauth = None
        self.sp = None
        
    def initialize(self, client_id, client_secret):
        """Initialize Spotify service with credentials"""
        self.client_id = client_id
        self.client_secret = client_secret
        
        # Initialize OAuth for user authentication
        self.sp_oauth = SpotifyOAuth(
            client_id=self.client_id,
            client_secret=self.client_secret,
            redirect_uri=self.redirect_uri,
            scope=self.scope,
            cache_path=None  # Don't use file cache, use session instead
        )
        
        # Initialize client credentials for public data
        client_credentials_manager = SpotifyClientCredentials(
            client_id=self.client_id,
            client_secret=self.client_secret
        )
        self.sp = spotipy.Spotify(client_credentials_manager=client_credentials_manager)
    
    def get_auth_url(self):
        """Get Spotify authorization URL"""
        if not self.sp_oauth:
            raise Exception("Spotify service not initialized")
        return self.sp_oauth.get_authorize_url()
    
    def get_access_token(self, code):
        """Exchange authorization code for access token"""
        if not self.sp_oauth:
            raise Exception("Spotify service not initialized")
        
        token_info = self.sp_oauth.get_access_token(code)
        return token_info
    
    def get_user_spotify_client(self, access_token):
        """Get authenticated Spotify client for user"""
        return spotipy.Spotify(auth=access_token)
    
    def search_tracks(self, query, limit=20, offset=0):
        """Search for tracks using public API"""
        if not self.sp:
            raise Exception("Spotify service not initialized")
        
        try:
            results = self.sp.search(q=query, type='track', limit=limit, offset=offset)
            tracks = []
            
            for item in results['tracks']['items']:
                track_data = self._format_track_data(item)
                tracks.append(track_data)
            
            return {
                'tracks': tracks,
                'total': results['tracks']['total'],
                'limit': limit,
                'offset': offset
            }
        except Exception as e:
            raise Exception(f"Error searching tracks: {str(e)}")
    
    def get_track_details(self, track_id):
        """Get detailed track information"""
        if not self.sp:
            raise Exception("Spotify service not initialized")
        
        try:
            track = self.sp.track(track_id)
            track_data = self._format_track_data(track)
            
            # Try to get audio features, but don't fail if unavailable
            try:
                audio_features = self.sp.audio_features([track_id])[0]
                if audio_features:
                    track_data['analysis'] = self._format_audio_features(audio_features)
            except Exception as e:
                # Audio features might not be available for all tracks
                print(f"Warning: Could not get audio features for track {track_id}: {str(e)}")
                track_data['analysis'] = None
            
            return track_data
        except Exception as e:
            raise Exception(f"Error getting track details: {str(e)}")
    
    def get_user_playlists(self, access_token, limit=20, offset=0):
        """Get user's playlists"""
        sp_user = self.get_user_spotify_client(access_token)
        
        try:
            results = sp_user.current_user_playlists(limit=limit, offset=offset)
            playlists = []
            
            for item in results['items']:
                playlist_data = {
                    'id': item['id'],
                    'name': item['name'],
                    'description': item.get('description', ''),
                    'track_count': item['tracks']['total'],
                    'public': item['public'],
                    'owner': item['owner']['display_name'],
                    'images': item.get('images', []),
                    'spotify_url': item['external_urls']['spotify']
                }
                playlists.append(playlist_data)
            
            return {
                'playlists': playlists,
                'total': results['total'],
                'limit': limit,
                'offset': offset
            }
        except Exception as e:
            raise Exception(f"Error getting user playlists: {str(e)}")
    
    def get_playlist_tracks(self, access_token, playlist_id, limit=50, offset=0):
        """Get tracks from a specific playlist"""
        sp_user = self.get_user_spotify_client(access_token)
        
        try:
            results = sp_user.playlist_tracks(playlist_id, limit=limit, offset=offset)
            tracks = []
            
            for item in results['items']:
                if item['track'] and item['track']['type'] == 'track':
                    track_data = self._format_track_data(item['track'])
                    tracks.append(track_data)
            
            return {
                'tracks': tracks,
                'total': results['total'],
                'limit': limit,
                'offset': offset
            }
        except Exception as e:
            raise Exception(f"Error getting playlist tracks: {str(e)}")
    
    def get_user_saved_tracks(self, access_token, limit=50, offset=0):
        """Get user's saved tracks (liked songs)"""
        sp_user = self.get_user_spotify_client(access_token)
        
        try:
            results = sp_user.current_user_saved_tracks(limit=limit, offset=offset)
            tracks = []
            
            for item in results['items']:
                track_data = self._format_track_data(item['track'])
                track_data['added_at'] = item['added_at']
                tracks.append(track_data)
            
            return {
                'tracks': tracks,
                'total': results['total'],
                'limit': limit,
                'offset': offset
            }
        except Exception as e:
            raise Exception(f"Error getting user saved tracks: {str(e)}")
    
    def get_audio_features(self, track_ids):
        """Get audio features for multiple tracks"""
        if not self.sp:
            raise Exception("Spotify service not initialized")
        
        try:
            # Spotify API allows max 100 tracks per request
            if len(track_ids) > 100:
                track_ids = track_ids[:100]
            
            audio_features = self.sp.audio_features(track_ids)
            formatted_features = []
            
            for features in audio_features:
                if features:
                    formatted_features.append(self._format_audio_features(features))
                else:
                    formatted_features.append(None)
            
            return formatted_features
        except Exception as e:
            raise Exception(f"Error getting audio features: {str(e)}")
    
    def _format_track_data(self, track):
        """Format Spotify track data to our internal format"""
        return {
            'id': str(uuid.uuid4()),  # Generate our own ID
            'spotify_id': track['id'],
            'title': track['name'],
            'artist': ', '.join([artist['name'] for artist in track['artists']]),
            'album': track['album']['name'],
            'duration_ms': track['duration_ms'],
            'release_date': track['album'].get('release_date'),
            'popularity': track.get('popularity', 0),
            'preview_url': track.get('preview_url'),
            'spotify_url': track['external_urls']['spotify'],
            'images': track['album'].get('images', []),
            'explicit': track.get('explicit', False)
        }
    
    def _format_audio_features(self, features):
        """Format Spotify audio features to our internal format"""
        # Convert Spotify key to Camelot code
        camelot_code = self._key_to_camelot(features.get('key'), features.get('mode'))
        
        return {
            'tempo': features.get('tempo'),
            'key_signature': self._key_to_string(features.get('key'), features.get('mode')),
            'camelot_code': camelot_code,
            'energy_level': features.get('energy'),
            'danceability': features.get('danceability'),
            'valence': features.get('valence'),
            'acousticness': features.get('acousticness'),
            'instrumentalness': features.get('instrumentalness'),
            'liveness': features.get('liveness'),
            'speechiness': features.get('speechiness'),
            'loudness': features.get('loudness'),
            'time_signature': features.get('time_signature')
        }
    
    def _key_to_string(self, key, mode):
        """Convert Spotify key/mode to string representation"""
        if key is None or mode is None:
            return "Unknown"
        
        keys = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        key_name = keys[key] if 0 <= key <= 11 else "Unknown"
        mode_name = "major" if mode == 1 else "minor"
        
        return f"{key_name} {mode_name}"
    
    def _key_to_camelot(self, key, mode):
        """Convert Spotify key/mode to Camelot wheel notation"""
        if key is None or mode is None:
            return "Unknown"
        
        # Camelot wheel mapping
        camelot_map = {
            # Major keys (mode = 1)
            1: {0: '8B', 1: '3B', 2: '10B', 3: '5B', 4: '12B', 5: '7B', 
                6: '2B', 7: '9B', 8: '4B', 9: '11B', 10: '6B', 11: '1B'},
            # Minor keys (mode = 0)
            0: {0: '5A', 1: '12A', 2: '7A', 3: '2A', 4: '9A', 5: '4A', 
                6: '11A', 7: '6A', 8: '1A', 9: '8A', 10: '3A', 11: '10A'}
        }
        
        if mode in camelot_map and key in camelot_map[mode]:
            return camelot_map[mode][key]
        
        return "Unknown"

# Global instance
spotify_service = SpotifyService()

