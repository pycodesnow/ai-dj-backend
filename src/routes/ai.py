from flask import Blueprint, request, jsonify
from src.models.track import db, Track, TrackAnalysis, MixingSession
from src.models.user import User
import random
import math
from datetime import datetime

ai_bp = Blueprint('ai', __name__)

@ai_bp.route('/ai/recommendations/next-track', methods=['GET'])
def get_next_track_recommendation():
    """Get AI recommendation for the next track to play"""
    try:
        current_track_id = request.args.get('current_track')
        context = request.args.get('context', 'party')  # party, chill, workout, etc.
        energy_direction = request.args.get('energy_direction', 'maintain')  # increase, decrease, maintain
        
        if not current_track_id:
            return jsonify({'error': 'current_track parameter is required'}), 400
        
        current_track = Track.query.get_or_404(current_track_id)
        
        if not current_track.analysis:
            return jsonify({'error': 'Analysis not available for current track'}), 404
        
        # Get AI recommendation based on context and energy direction
        recommendation = get_intelligent_recommendation(
            current_track, 
            context, 
            energy_direction
        )
        
        if not recommendation:
            return jsonify({'error': 'No suitable recommendations found'}), 404
        
        # Calculate transition parameters
        transition_params = calculate_transition_parameters(current_track, recommendation)
        
        return jsonify({
            'current_track': current_track.to_dict(),
            'recommended_track': recommendation.to_dict(),
            'transition_parameters': transition_params,
            'reasoning': generate_recommendation_reasoning(current_track, recommendation, context, energy_direction),
            'confidence': calculate_recommendation_confidence(current_track, recommendation)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ai_bp.route('/ai/recommendations/playlist', methods=['POST'])
def generate_ai_playlist():
    """Generate an AI-curated playlist based on seed tracks and preferences"""
    try:
        data = request.get_json()
        seed_track_ids = data.get('seed_tracks', [])
        target_duration = data.get('target_duration', 60)  # minutes
        context = data.get('context', 'party')
        energy_progression = data.get('energy_progression', 'build')  # build, maintain, wind_down
        
        if not seed_track_ids:
            return jsonify({'error': 'At least one seed track is required'}), 400
        
        # Get seed tracks
        seed_tracks = Track.query.filter(Track.id.in_(seed_track_ids)).all()
        
        if not seed_tracks:
            return jsonify({'error': 'No valid seed tracks found'}), 404
        
        # Generate playlist
        playlist = generate_intelligent_playlist(
            seed_tracks, 
            target_duration, 
            context, 
            energy_progression
        )
        
        return jsonify({
            'playlist': [track.to_dict() for track in playlist],
            'total_duration_ms': sum(track.duration_ms for track in playlist),
            'track_count': len(playlist),
            'energy_progression': energy_progression,
            'context': context
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ai_bp.route('/ai/mixing/analyze-transition', methods=['POST'])
def analyze_transition():
    """Analyze the compatibility between two tracks for mixing"""
    try:
        data = request.get_json()
        from_track_id = data.get('from_track')
        to_track_id = data.get('to_track')
        
        if not from_track_id or not to_track_id:
            return jsonify({'error': 'Both from_track and to_track are required'}), 400
        
        from_track = Track.query.get_or_404(from_track_id)
        to_track = Track.query.get_or_404(to_track_id)
        
        if not from_track.analysis or not to_track.analysis:
            return jsonify({'error': 'Analysis not available for one or both tracks'}), 404
        
        # Analyze transition compatibility
        compatibility = analyze_track_compatibility(from_track, to_track)
        transition_params = calculate_transition_parameters(from_track, to_track)
        
        return jsonify({
            'from_track': from_track.to_dict(),
            'to_track': to_track.to_dict(),
            'compatibility': compatibility,
            'transition_parameters': transition_params,
            'recommendations': generate_transition_recommendations(from_track, to_track)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ai_bp.route('/ai/mixing/suggested-effects', methods=['GET'])
def get_suggested_effects():
    """Get AI-suggested effects for a transition"""
    try:
        from_track_id = request.args.get('from_track')
        to_track_id = request.args.get('to_track')
        transition_type = request.args.get('transition_type', 'crossfade')
        
        if not from_track_id or not to_track_id:
            return jsonify({'error': 'Both from_track and to_track parameters are required'}), 400
        
        from_track = Track.query.get_or_404(from_track_id)
        to_track = Track.query.get_or_404(to_track_id)
        
        # Generate effect suggestions
        effects = suggest_transition_effects(from_track, to_track, transition_type)
        
        return jsonify({
            'suggested_effects': effects,
            'transition_type': transition_type,
            'from_track': from_track.to_dict(),
            'to_track': to_track.to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ai_bp.route('/ai/preferences/profile', methods=['GET'])
def get_ai_preferences():
    """Get user's AI preference profile"""
    try:
        # In a real implementation, this would be user-specific
        # For now, return default preferences
        preferences = {
            'mixing_style': 'smooth',  # smooth, creative, aggressive
            'energy_preference': 'build',  # build, maintain, varied
            'genre_preferences': ['Electronic', 'House', 'Techno'],
            'key_mixing_strictness': 0.8,  # 0-1, how strict about harmonic mixing
            'tempo_variation_tolerance': 0.1,  # 0-1, how much tempo variation is acceptable
            'transition_duration_preference': 'medium',  # short, medium, long
            'effect_usage_preference': 'moderate'  # minimal, moderate, heavy
        }
        
        return jsonify({
            'preferences': preferences,
            'last_updated': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def get_intelligent_recommendation(current_track, context, energy_direction):
    """Get an intelligent track recommendation based on AI analysis"""
    current_analysis = current_track.analysis
    
    # Define energy adjustment based on direction
    energy_adjustment = {
        'increase': 0.1,
        'decrease': -0.1,
        'maintain': 0.0
    }.get(energy_direction, 0.0)
    
    target_energy = max(0.0, min(1.0, current_analysis.energy_level + energy_adjustment))
    
    # Get compatible keys
    compatible_keys = get_compatible_keys(current_analysis.camelot_code)
    
    # Build query for recommendations
    query = Track.query.join(TrackAnalysis).filter(
        Track.id != current_track.id,
        TrackAnalysis.camelot_code.in_(compatible_keys)
    )
    
    # Apply context-specific filters
    if context == 'party':
        query = query.filter(
            TrackAnalysis.energy_level >= 0.6,
            TrackAnalysis.danceability >= 0.7
        )
    elif context == 'chill':
        query = query.filter(
            TrackAnalysis.energy_level <= 0.6,
            TrackAnalysis.valence >= 0.4
        )
    elif context == 'workout':
        query = query.filter(
            TrackAnalysis.energy_level >= 0.8,
            TrackAnalysis.tempo >= 120
        )
    
    candidates = query.all()
    
    if not candidates:
        return None
    
    # Score candidates based on multiple factors
    scored_candidates = []
    for candidate in candidates:
        score = calculate_recommendation_score(current_track, candidate, target_energy, context)
        scored_candidates.append((candidate, score))
    
    # Sort by score and return the best match
    scored_candidates.sort(key=lambda x: x[1], reverse=True)
    return scored_candidates[0][0] if scored_candidates else None

def calculate_recommendation_score(current_track, candidate_track, target_energy, context):
    """Calculate a recommendation score for a candidate track"""
    current_analysis = current_track.analysis
    candidate_analysis = candidate_track.analysis
    
    score = 0.0
    
    # Energy level similarity (30% weight)
    energy_diff = abs(candidate_analysis.energy_level - target_energy)
    energy_score = max(0, 1 - energy_diff * 2)  # Penalize large energy differences
    score += energy_score * 0.3
    
    # Tempo compatibility (25% weight)
    tempo_diff = abs(candidate_analysis.tempo - current_analysis.tempo)
    tempo_score = max(0, 1 - tempo_diff / 50)  # Penalize tempo differences > 50 BPM
    score += tempo_score * 0.25
    
    # Key compatibility (20% weight)
    key_score = 1.0 if is_key_compatible(current_analysis.camelot_code, candidate_analysis.camelot_code) else 0.5
    score += key_score * 0.2
    
    # Danceability (15% weight)
    danceability_score = candidate_analysis.danceability or 0.5
    score += danceability_score * 0.15
    
    # Context-specific scoring (10% weight)
    context_score = 0.5
    if context == 'party':
        context_score = (candidate_analysis.energy_level + candidate_analysis.danceability) / 2
    elif context == 'chill':
        context_score = (candidate_analysis.valence + (1 - candidate_analysis.energy_level)) / 2
    elif context == 'workout':
        context_score = candidate_analysis.energy_level
    
    score += context_score * 0.1
    
    return score

def calculate_transition_parameters(from_track, to_track):
    """Calculate optimal transition parameters between two tracks"""
    from_analysis = from_track.analysis
    to_analysis = to_track.analysis
    
    # Calculate tempo adjustment needed
    tempo_ratio = to_analysis.tempo / from_analysis.tempo
    tempo_adjustment = (tempo_ratio - 1.0) * 100  # Percentage change
    
    # Calculate optimal crossfade duration based on tempo and energy
    base_duration = 8000  # 8 seconds base
    energy_factor = (from_analysis.energy_level + to_analysis.energy_level) / 2
    crossfade_duration = int(base_duration * (1 + energy_factor * 0.5))
    
    # Determine crossfade curve based on energy levels
    if from_analysis.energy_level > to_analysis.energy_level:
        crossfade_curve = 'fade_out_slow'
    elif from_analysis.energy_level < to_analysis.energy_level:
        crossfade_curve = 'fade_in_fast'
    else:
        crossfade_curve = 'linear'
    
    return {
        'tempo_adjustment': round(tempo_adjustment, 2),
        'crossfade_duration_ms': crossfade_duration,
        'crossfade_curve': crossfade_curve,
        'key_adjustment': calculate_key_adjustment(from_analysis.camelot_code, to_analysis.camelot_code),
        'recommended_mix_point': calculate_optimal_mix_point(from_track, to_track)
    }

def analyze_track_compatibility(from_track, to_track):
    """Analyze how compatible two tracks are for mixing"""
    from_analysis = from_track.analysis
    to_analysis = to_track.analysis
    
    # Key compatibility
    key_compatible = is_key_compatible(from_analysis.camelot_code, to_analysis.camelot_code)
    key_score = 1.0 if key_compatible else 0.3
    
    # Tempo compatibility
    tempo_diff = abs(from_analysis.tempo - to_analysis.tempo)
    tempo_score = max(0, 1 - tempo_diff / 50)
    
    # Energy compatibility
    energy_diff = abs(from_analysis.energy_level - to_analysis.energy_level)
    energy_score = max(0, 1 - energy_diff * 2)
    
    # Overall compatibility
    overall_score = (key_score * 0.4 + tempo_score * 0.35 + energy_score * 0.25)
    
    return {
        'overall_score': round(overall_score, 3),
        'key_compatibility': {
            'compatible': key_compatible,
            'score': round(key_score, 3),
            'from_key': from_analysis.camelot_code,
            'to_key': to_analysis.camelot_code
        },
        'tempo_compatibility': {
            'score': round(tempo_score, 3),
            'tempo_difference': round(tempo_diff, 1),
            'from_tempo': from_analysis.tempo,
            'to_tempo': to_analysis.tempo
        },
        'energy_compatibility': {
            'score': round(energy_score, 3),
            'energy_difference': round(energy_diff, 3),
            'from_energy': from_analysis.energy_level,
            'to_energy': to_analysis.energy_level
        }
    }

def generate_intelligent_playlist(seed_tracks, target_duration_minutes, context, energy_progression):
    """Generate an intelligent playlist based on seed tracks and preferences"""
    target_duration_ms = target_duration_minutes * 60 * 1000
    playlist = []
    current_duration = 0
    
    # Start with a random seed track
    current_track = random.choice(seed_tracks)
    playlist.append(current_track)
    current_duration += current_track.duration_ms
    
    # Generate energy curve based on progression type
    total_tracks_estimate = target_duration_ms // 240000  # Assume 4-minute average
    energy_curve = generate_energy_curve(energy_progression, total_tracks_estimate)
    
    track_index = 1
    while current_duration < target_duration_ms and track_index < len(energy_curve):
        target_energy = energy_curve[track_index]
        
        # Determine energy direction
        if track_index > 0:
            prev_energy = energy_curve[track_index - 1]
            if target_energy > prev_energy + 0.1:
                energy_direction = 'increase'
            elif target_energy < prev_energy - 0.1:
                energy_direction = 'decrease'
            else:
                energy_direction = 'maintain'
        else:
            energy_direction = 'maintain'
        
        # Get next recommendation
        next_track = get_intelligent_recommendation(current_track, context, energy_direction)
        
        if next_track and next_track not in playlist:
            playlist.append(next_track)
            current_duration += next_track.duration_ms
            current_track = next_track
            track_index += 1
        else:
            # If no good recommendation found, break to avoid infinite loop
            break
    
    return playlist

def generate_energy_curve(progression_type, num_tracks):
    """Generate an energy curve for playlist progression"""
    if progression_type == 'build':
        return [0.5 + (i / num_tracks) * 0.4 for i in range(num_tracks)]
    elif progression_type == 'wind_down':
        return [0.9 - (i / num_tracks) * 0.4 for i in range(num_tracks)]
    elif progression_type == 'maintain':
        return [0.7] * num_tracks
    else:  # varied
        return [0.5 + 0.3 * math.sin(i * math.pi / (num_tracks / 4)) for i in range(num_tracks)]

def suggest_transition_effects(from_track, to_track, transition_type):
    """Suggest effects for a transition between tracks"""
    from_analysis = from_track.analysis
    to_analysis = to_track.analysis
    
    effects = []
    
    # Basic crossfade
    effects.append({
        'type': 'crossfade',
        'parameters': {
            'duration_ms': 8000,
            'curve': 'linear'
        },
        'confidence': 0.9
    })
    
    # Tempo-based effects
    tempo_diff = abs(from_analysis.tempo - to_analysis.tempo)
    if tempo_diff > 10:
        effects.append({
            'type': 'tempo_sync',
            'parameters': {
                'sync_duration_ms': 4000,
                'method': 'gradual'
            },
            'confidence': 0.8
        })
    
    # Energy-based effects
    energy_diff = to_analysis.energy_level - from_analysis.energy_level
    if energy_diff > 0.2:
        effects.append({
            'type': 'buildup',
            'parameters': {
                'filter_sweep': True,
                'reverb_increase': True
            },
            'confidence': 0.7
        })
    elif energy_diff < -0.2:
        effects.append({
            'type': 'breakdown',
            'parameters': {
                'low_pass_filter': True,
                'volume_duck': True
            },
            'confidence': 0.7
        })
    
    return effects

def get_compatible_keys(camelot_code):
    """Get compatible keys based on Camelot wheel"""
    if not camelot_code or len(camelot_code) != 3:
        return []
    
    try:
        number = int(camelot_code[:-1])
        letter = camelot_code[-1]
    except ValueError:
        return []
    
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

def is_key_compatible(key1, key2):
    """Check if two keys are compatible for mixing"""
    compatible_keys = get_compatible_keys(key1)
    return key2 in compatible_keys

def calculate_key_adjustment(from_key, to_key):
    """Calculate semitone adjustment needed between keys"""
    # Simplified key adjustment calculation
    # In a real implementation, this would be more sophisticated
    if from_key == to_key:
        return 0
    elif is_key_compatible(from_key, to_key):
        return random.choice([-1, 0, 1])  # Small adjustment
    else:
        return random.choice([-3, -2, 2, 3])  # Larger adjustment

def calculate_optimal_mix_point(from_track, to_track):
    """Calculate the optimal point to start mixing in the next track"""
    # Simplified calculation - in reality this would analyze track structure
    from_duration = from_track.duration_ms
    mix_point = from_duration * 0.75  # Start mixing at 75% through the track
    return int(mix_point)

def generate_recommendation_reasoning(current_track, recommended_track, context, energy_direction):
    """Generate human-readable reasoning for the recommendation"""
    current_analysis = current_track.analysis
    recommended_analysis = recommended_track.analysis
    
    reasons = []
    
    # Key compatibility
    if is_key_compatible(current_analysis.camelot_code, recommended_analysis.camelot_code):
        reasons.append(f"Harmonically compatible keys ({current_analysis.camelot_code} → {recommended_analysis.camelot_code})")
    
    # Tempo similarity
    tempo_diff = abs(current_analysis.tempo - recommended_analysis.tempo)
    if tempo_diff < 10:
        reasons.append(f"Similar tempo ({recommended_analysis.tempo:.0f} BPM)")
    
    # Energy progression
    energy_diff = recommended_analysis.energy_level - current_analysis.energy_level
    if energy_direction == 'increase' and energy_diff > 0:
        reasons.append("Increases energy as requested")
    elif energy_direction == 'decrease' and energy_diff < 0:
        reasons.append("Decreases energy as requested")
    elif energy_direction == 'maintain' and abs(energy_diff) < 0.1:
        reasons.append("Maintains similar energy level")
    
    # Context appropriateness
    if context == 'party' and recommended_analysis.danceability > 0.7:
        reasons.append("High danceability for party context")
    
    return "; ".join(reasons) if reasons else "Good overall compatibility"

def calculate_recommendation_confidence(current_track, recommended_track):
    """Calculate confidence score for the recommendation"""
    compatibility = analyze_track_compatibility(current_track, recommended_track)
    return compatibility['overall_score']

