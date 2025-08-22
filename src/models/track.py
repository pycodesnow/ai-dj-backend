from src.models.user import db
from datetime import datetime
import uuid

class Track(db.Model):
    __tablename__ = 'tracks'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(500), nullable=False)
    artist = db.Column(db.String(500), nullable=False)
    album = db.Column(db.String(500))
    duration_ms = db.Column(db.Integer, nullable=False)
    release_date = db.Column(db.Date)
    genres = db.Column(db.Text)  # JSON string of genres
    spotify_id = db.Column(db.String(255))
    apple_music_id = db.Column(db.String(255))
    preview_url = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to track analysis
    analysis = db.relationship('TrackAnalysis', backref='track', uselist=False, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'artist': self.artist,
            'album': self.album,
            'duration_ms': self.duration_ms,
            'release_date': self.release_date.isoformat() if self.release_date else None,
            'genres': self.genres,
            'spotify_id': self.spotify_id,
            'apple_music_id': self.apple_music_id,
            'preview_url': self.preview_url,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'analysis': self.analysis.to_dict() if self.analysis else None
        }

class TrackAnalysis(db.Model):
    __tablename__ = 'track_analysis'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    track_id = db.Column(db.String(36), db.ForeignKey('tracks.id'), nullable=False)
    tempo = db.Column(db.Float)
    key_signature = db.Column(db.String(10))
    camelot_code = db.Column(db.String(3))
    energy_level = db.Column(db.Float)
    danceability = db.Column(db.Float)
    valence = db.Column(db.Float)
    acousticness = db.Column(db.Float)
    instrumentalness = db.Column(db.Float)
    liveness = db.Column(db.Float)
    speechiness = db.Column(db.Float)
    loudness = db.Column(db.Float)
    analysis_version = db.Column(db.String(20), default='1.0')
    analyzed_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'track_id': self.track_id,
            'tempo': self.tempo,
            'key_signature': self.key_signature,
            'camelot_code': self.camelot_code,
            'energy_level': self.energy_level,
            'danceability': self.danceability,
            'valence': self.valence,
            'acousticness': self.acousticness,
            'instrumentalness': self.instrumentalness,
            'liveness': self.liveness,
            'speechiness': self.speechiness,
            'loudness': self.loudness,
            'analysis_version': self.analysis_version,
            'analyzed_at': self.analyzed_at.isoformat()
        }

class MixingSession(db.Model):
    __tablename__ = 'mixing_sessions'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), nullable=False)  # Removed FK constraint for now
    session_name = db.Column(db.String(255))
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime)
    total_duration_ms = db.Column(db.Integer)
    track_count = db.Column(db.Integer, default=0)
    ai_assistance_level = db.Column(db.String(20), default='full')
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'session_name': self.session_name,
            'started_at': self.started_at.isoformat(),
            'ended_at': self.ended_at.isoformat() if self.ended_at else None,
            'total_duration_ms': self.total_duration_ms,
            'track_count': self.track_count,
            'ai_assistance_level': self.ai_assistance_level
        }

