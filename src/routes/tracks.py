from flask import Blueprint, request, jsonify
from src.models.track import db, Track, TrackAnalysis
from src.models.user import User
import json
import random
import math

tracks_bp = Blueprint('tracks', __name__)

# Sample track data for demonstration
SAMPLE_TRACKS = [
    {
        'title': 'One More Time',
        'artist': 'Daft Punk',
        'album': 'Discovery',
        'duration_ms': 320000,
        'genres': '["Electronic", "House"]',
        'tempo': 123.0,
        'key_signature': 'F# minor',
        'camelot_code': '11A',
        'energy_level': 0.85,
        'danceability': 0.92
    },
    {
        'title': 'Levels',
        'artist': 'Avicii',
        'album': 'Levels',
        'duration_ms': 202000,
        'genres': '["Electronic", "Progressive House"]',
        'tempo': 126.0,
        'key_signature': 'C minor',
        'camelot_code': '5A',
        'energy_level': 0.88,
        'danceability': 0.89
    },
    {
        'title': 'Titanium',
        'artist': 'David Guetta ft. Sia',
        'album': 'Nothing but the Beat',
        'duration_ms': 245000,
        'genres': '["Electronic", "Pop"]',
        'tempo': 126.0,
        'key_signature': 'F major',
        'camelot_code': '7B',
        'energy_level': 0.82,
        'danceability': 0.85
    },
    {
        'title': 'Strobe',
        'artist': 'Deadmau5',
        'album': 'For Lack of a Better Name',
        'duration_ms': 636000,
        'genres': '["Electronic", "Progressive House"]',
        'tempo': 128.0,
        'key_signature': 'D minor',
        'camelot_code': '7A',
        'energy_level': 0.75,
        'danceability': 0.78
    },
    {
        'title': 'Clarity',
        'artist': 'Zedd ft. Foxes',
        'album': 'Clarity',
        'duration_ms': 271000,
        'genres': '["Electronic", "Electro House"]',
        'tempo': 128.0,
        'key_signature': 'G major',
        'camelot_code': '9B',
        'energy_level': 0.80,
        'danceability': 0.83
    }
]

@tracks_bp.route('/tracks', methods=['GET'])
def get_tracks():
    """Get all tracks with optional filtering"""
    try:
        # Get query parameters
        search = request.args.get('search', '')
        genre = request.args.get('genre', '')
        key = request.args.get('key', '')
        tempo_min = request.args.get('tempo_min', type=float)
        tempo_max = request.args.get('tempo_max', type=float)
        limit = request.args.get('limit', 50, type=int)
        
        # Build query
        query = Track.query
        
        if search:
            query = query.filter(
                (Track.title.ilike(f'%{search}%')) |
                (Track.artist.ilike(f'%{search}%')) |
                (Track.album.ilike(f'%{search}%'))
            )
        
        if genre:
            query = query.filter(Track.genres.ilike(f'%{genre}%'))
        
        # Join with analysis for tempo and key filtering
        if key or tempo_min or tempo_max:
            query = query.join(TrackAnalysis)
            
            if key:
                query = query.filter(TrackAnalysis.camelot_code == key)
            
            if tempo_min:
                query = query.filter(TrackAnalysis.tempo >= tempo_min)
                
            if tempo_max:
                query = query.filter(TrackAnalysis.tempo <= tempo_max)
        
        tracks = query.limit(limit).all()
        
        return jsonify({
            'tracks': [track.to_dict() for track in tracks],
            'total': len(tracks)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@tracks_bp.route('/tracks/<track_id>', methods=['GET'])
def get_track(track_id):
    """Get a specific track by ID"""
    try:
        track = Track.query.get_or_404(track_id)
        return jsonify(track.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@tracks_bp.route('/tracks/<track_id>/analysis', methods=['GET'])
def get_track_analysis(track_id):
    """Get analysis data for a specific track"""
    try:
        track = Track.query.get_or_404(track_id)
        if not track.analysis:
            return jsonify({'error': 'Analysis not available for this track'}), 404
        
        return jsonify(track.analysis.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@tracks_bp.route('/tracks/<track_id>/recommendations', methods=['GET'])
def get_track_recommendations(track_id):
    """Get AI recommendations based on a track"""
    try:
        current_track = Track.query.get_or_404(track_id)
        
        if not current_track.analysis:
            return jsonify({'error': 'Analysis not available for current track'}), 404
        
        # Simple recommendation algorithm based on key compatibility and similar energy
        current_analysis = current_track.analysis
        current_camelot = current_analysis.camelot_code
        current_energy = current_analysis.energy_level
        
        # Find compatible keys (Camelot wheel logic)
        compatible_keys = get_compatible_keys(current_camelot)
        
        # Query for tracks with compatible keys and similar energy
        recommendations = Track.query.join(TrackAnalysis).filter(
            TrackAnalysis.camelot_code.in_(compatible_keys),
            TrackAnalysis.energy_level.between(current_energy - 0.2, current_energy + 0.2),
            Track.id != track_id
        ).limit(10).all()
        
        # Sort by energy similarity
        recommendations.sort(key=lambda t: abs(t.analysis.energy_level - current_energy))
        
        return jsonify({
            'current_track': current_track.to_dict(),
            'recommendations': [track.to_dict() for track in recommendations[:5]],
            'reasoning': f'Tracks compatible with {current_camelot} key and similar energy level ({current_energy:.2f})'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@tracks_bp.route('/tracks/search', methods=['GET'])
def search_tracks():
    """Search tracks with advanced filters"""
    try:
        query_text = request.args.get('q', '')
        genre = request.args.get('genre', '')
        key = request.args.get('key', '')
        energy_min = request.args.get('energy_min', type=float)
        energy_max = request.args.get('energy_max', type=float)
        tempo_min = request.args.get('tempo_min', type=float)
        tempo_max = request.args.get('tempo_max', type=float)
        limit = request.args.get('limit', 20, type=int)
        
        query = Track.query
        
        if query_text:
            query = query.filter(
                (Track.title.ilike(f'%{query_text}%')) |
                (Track.artist.ilike(f'%{query_text}%'))
            )
        
        # Join with analysis for advanced filtering
        if any([key, energy_min, energy_max, tempo_min, tempo_max]):
            query = query.join(TrackAnalysis)
            
            if key:
                query = query.filter(TrackAnalysis.camelot_code == key)
            if energy_min:
                query = query.filter(TrackAnalysis.energy_level >= energy_min)
            if energy_max:
                query = query.filter(TrackAnalysis.energy_level <= energy_max)
            if tempo_min:
                query = query.filter(TrackAnalysis.tempo >= tempo_min)
            if tempo_max:
                query = query.filter(TrackAnalysis.tempo <= tempo_max)
        
        tracks = query.limit(limit).all()
        
        return jsonify({
            'tracks': [track.to_dict() for track in tracks],
            'query': query_text,
            'filters': {
                'genre': genre,
                'key': key,
                'energy_range': [energy_min, energy_max],
                'tempo_range': [tempo_min, tempo_max]
            }
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@tracks_bp.route('/tracks/initialize-sample-data', methods=['POST'])
def initialize_sample_data():
    """Initialize the database with sample tracks for demonstration"""
    try:
        # Check if tracks already exist
        if Track.query.count() > 0:
            return jsonify({'message': 'Sample data already exists'}), 200
        
        # Create sample tracks
        for track_data in SAMPLE_TRACKS:
            # Create track
            track = Track(
                title=track_data['title'],
                artist=track_data['artist'],
                album=track_data['album'],
                duration_ms=track_data['duration_ms'],
                genres=track_data['genres']
            )
            
            db.session.add(track)
            db.session.flush()  # Get the track ID
            
            # Create analysis
            analysis = TrackAnalysis(
                track_id=track.id,
                tempo=track_data['tempo'],
                key_signature=track_data['key_signature'],
                camelot_code=track_data['camelot_code'],
                energy_level=track_data['energy_level'],
                danceability=track_data['danceability'],
                valence=random.uniform(0.3, 0.9),
                acousticness=random.uniform(0.0, 0.3),
                instrumentalness=random.uniform(0.0, 0.8),
                liveness=random.uniform(0.0, 0.3),
                speechiness=random.uniform(0.0, 0.2),
                loudness=random.uniform(-15.0, -5.0)
            )
            
            db.session.add(analysis)
        
        db.session.commit()
        
        return jsonify({
            'message': f'Successfully created {len(SAMPLE_TRACKS)} sample tracks',
            'tracks_created': len(SAMPLE_TRACKS)
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

def get_compatible_keys(camelot_code):
    """Get compatible keys based on Camelot wheel"""
    if not camelot_code or len(camelot_code) != 3:
        return []
    
    number = int(camelot_code[:-1])
    letter = camelot_code[-1]
    
    compatible = [camelot_code]  # Same key
    
    # Adjacent numbers (±1)
    prev_num = 12 if number == 1 else number - 1
    next_num = 1 if number == 12 else number + 1
    
    compatible.extend([
        f"{prev_num}{letter}",
        f"{next_num}{letter}",
        f"{number}{'A' if letter == 'B' else 'B'}"  # Switch between major/minor
    ])
    
    return compatible

