from flask import Blueprint, request, jsonify, session, redirect, current_app
from src.services.spotify_service import spotify_service
from src.models.track import db, Track, TrackAnalysis
import json
from datetime import datetime
import uuid

spotify_bp = Blueprint('spotify', __name__)

@spotify_bp.route('/spotify/auth/login', methods=['GET'])
def spotify_login():
    """Initiate Spotify OAuth flow"""
    try:
        # Initialize Spotify service with app credentials
        client_id = current_app.config.get('SPOTIPY_CLIENT_ID')
        client_secret = current_app.config.get('SPOTIPY_CLIENT_SECRET')
        
        if not client_id or not client_secret:
            return jsonify({'error': 'Spotify credentials not configured'}), 500
        
        spotify_service.initialize(client_id, client_secret)
        auth_url = spotify_service.get_auth_url()
        
        return jsonify({
            'auth_url': auth_url,
            'message': 'Redirect user to this URL for Spotify authentication'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/auth/callback', methods=['POST'])
def spotify_callback():
    """Handle Spotify OAuth callback"""
    try:
        data = request.get_json()
        code = data.get('code')
        
        if not code:
            return jsonify({'error': 'Authorization code required'}), 400
        
        # Exchange code for access token
        token_info = spotify_service.get_access_token(code)
        
        # Store token in session (in production, use secure storage)
        session['spotify_token'] = token_info
        
        return jsonify({
            'message': 'Successfully authenticated with Spotify',
            'access_token': token_info.get('access_token'),
            'expires_in': token_info.get('expires_in')
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/search', methods=['GET'])
def search_spotify_tracks():
    """Search Spotify tracks"""
    try:
        query = request.args.get('q', '')
        limit = request.args.get('limit', 20, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        if not query:
            return jsonify({'error': 'Search query required'}), 400
        
        # Initialize Spotify service
        client_id = current_app.config.get('SPOTIPY_CLIENT_ID')
        client_secret = current_app.config.get('SPOTIPY_CLIENT_SECRET')
        spotify_service.initialize(client_id, client_secret)
        
        # Search tracks
        results = spotify_service.search_tracks(query, limit, offset)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/track/<track_id>', methods=['GET'])
def get_spotify_track_details(track_id):
    """Get detailed Spotify track information with audio features"""
    try:
        # Initialize Spotify service
        client_id = current_app.config.get('SPOTIPY_CLIENT_ID')
        client_secret = current_app.config.get('SPOTIPY_CLIENT_SECRET')
        spotify_service.initialize(client_id, client_secret)
        
        # Get track details
        track_data = spotify_service.get_track_details(track_id)
        
        return jsonify(track_data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/user/playlists', methods=['GET'])
def get_user_playlists():
    """Get user's Spotify playlists"""
    try:
        # Check if user is authenticated
        token_info = session.get('spotify_token')
        if not token_info:
            return jsonify({'error': 'User not authenticated with Spotify'}), 401
        
        access_token = token_info.get('access_token')
        limit = request.args.get('limit', 20, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Get playlists
        results = spotify_service.get_user_playlists(access_token, limit, offset)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/user/saved-tracks', methods=['GET'])
def get_user_saved_tracks():
    """Get user's saved tracks (liked songs)"""
    try:
        # Check if user is authenticated
        token_info = session.get('spotify_token')
        if not token_info:
            return jsonify({'error': 'User not authenticated with Spotify'}), 401
        
        access_token = token_info.get('access_token')
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Get saved tracks
        results = spotify_service.get_user_saved_tracks(access_token, limit, offset)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/playlist/<playlist_id>/tracks', methods=['GET'])
def get_playlist_tracks(playlist_id):
    """Get tracks from a specific playlist"""
    try:
        # Check if user is authenticated
        token_info = session.get('spotify_token')
        if not token_info:
            return jsonify({'error': 'User not authenticated with Spotify'}), 401
        
        access_token = token_info.get('access_token')
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Get playlist tracks
        results = spotify_service.get_playlist_tracks(access_token, playlist_id, limit, offset)
        
        return jsonify(results)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/import-tracks', methods=['POST'])
def import_spotify_tracks():
    """Import Spotify tracks to local database with audio analysis"""
    try:
        data = request.get_json()
        track_ids = data.get('track_ids', [])
        
        if not track_ids:
            return jsonify({'error': 'Track IDs required'}), 400
        
        # Initialize Spotify service
        client_id = current_app.config.get('SPOTIPY_CLIENT_ID')
        client_secret = current_app.config.get('SPOTIPY_CLIENT_SECRET')
        spotify_service.initialize(client_id, client_secret)
        
        imported_tracks = []
        errors = []
        
        for spotify_track_id in track_ids:
            try:
                # Check if track already exists
                existing_track = Track.query.filter_by(spotify_id=spotify_track_id).first()
                if existing_track:
                    imported_tracks.append(existing_track.to_dict())
                    continue
                
                # Get track details from Spotify
                track_data = spotify_service.get_track_details(spotify_track_id)
                
                # Create track record
                track = Track(
                    title=track_data['title'],
                    artist=track_data['artist'],
                    album=track_data['album'],
                    duration_ms=track_data['duration_ms'],
                    spotify_id=track_data['spotify_id'],
                    preview_url=track_data.get('preview_url'),
                    release_date=datetime.strptime(track_data['release_date'], '%Y-%m-%d').date() if track_data.get('release_date') else None
                )
                
                db.session.add(track)
                db.session.flush()  # Get the track ID
                
                # Create analysis record if audio features available
                if 'analysis' in track_data and track_data['analysis']:
                    analysis_data = track_data['analysis']
                    analysis = TrackAnalysis(
                        track_id=track.id,
                        tempo=analysis_data.get('tempo'),
                        key_signature=analysis_data.get('key_signature'),
                        camelot_code=analysis_data.get('camelot_code'),
                        energy_level=analysis_data.get('energy_level'),
                        danceability=analysis_data.get('danceability'),
                        valence=analysis_data.get('valence'),
                        acousticness=analysis_data.get('acousticness'),
                        instrumentalness=analysis_data.get('instrumentalness'),
                        liveness=analysis_data.get('liveness'),
                        speechiness=analysis_data.get('speechiness'),
                        loudness=analysis_data.get('loudness')
                    )
                    db.session.add(analysis)
                
                db.session.commit()
                imported_tracks.append(track.to_dict())
                
            except Exception as e:
                errors.append({
                    'track_id': spotify_track_id,
                    'error': str(e)
                })
                db.session.rollback()
        
        return jsonify({
            'imported_tracks': imported_tracks,
            'imported_count': len(imported_tracks),
            'errors': errors,
            'error_count': len(errors)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/recommendations', methods=['GET'])
def get_spotify_recommendations():
    """Get Spotify recommendations based on seed tracks"""
    try:
        # Get parameters
        seed_tracks = request.args.getlist('seed_tracks')
        seed_artists = request.args.getlist('seed_artists')
        seed_genres = request.args.getlist('seed_genres')
        limit = request.args.get('limit', 20, type=int)
        
        # Spotify requires at least one seed
        if not seed_tracks and not seed_artists and not seed_genres:
            return jsonify({'error': 'At least one seed parameter required'}), 400
        
        # Initialize Spotify service
        client_id = current_app.config.get('SPOTIPY_CLIENT_ID')
        client_secret = current_app.config.get('SPOTIPY_CLIENT_SECRET')
        spotify_service.initialize(client_id, client_secret)
        
        # Get recommendations from Spotify
        recommendations = spotify_service.sp.recommendations(
            seed_tracks=seed_tracks[:5],  # Max 5 seeds
            seed_artists=seed_artists[:5],
            seed_genres=seed_genres[:5],
            limit=limit
        )
        
        # Format recommendations
        tracks = []
        for track in recommendations['tracks']:
            track_data = spotify_service._format_track_data(track)
            tracks.append(track_data)
        
        return jsonify({
            'tracks': tracks,
            'seeds': {
                'tracks': seed_tracks,
                'artists': seed_artists,
                'genres': seed_genres
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@spotify_bp.route('/spotify/auth/status', methods=['GET'])
def get_auth_status():
    """Check Spotify authentication status"""
    try:
        token_info = session.get('spotify_token')
        
        if not token_info:
            return jsonify({
                'authenticated': False,
                'message': 'Not authenticated with Spotify'
            })
        
        # Check if token is still valid (basic check)
        access_token = token_info.get('access_token')
        if not access_token:
            return jsonify({
                'authenticated': False,
                'message': 'Invalid token'
            })
        
        return jsonify({
            'authenticated': True,
            'expires_in': token_info.get('expires_in'),
            'message': 'Authenticated with Spotify'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

