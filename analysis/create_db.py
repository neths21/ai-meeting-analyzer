import os
from sqlalchemy import create_engine, Column, Integer, String, Float, Text, text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Create database engine
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)

# Create base class for declarative models
Base = declarative_base()

class Meeting(Base):
    __tablename__ = 'meetings_ml'

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    overall_topic_drift = Column(Float)

    # Relationships
    topics = relationship("Topic", back_populates="meeting", cascade="all, delete-orphan")
    speaker_contributions = relationship("SpeakerContribution", back_populates="meeting", cascade="all, delete-orphan")
    speaker_transitions = relationship("SpeakerTransition", back_populates="meeting", cascade="all, delete-orphan")

class Topic(Base):
    __tablename__ = 'topics'

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey('meetings_ml.id'), nullable=False)
    meeting_title = Column(String(255), nullable=False)
    topic = Column(Text, nullable=False)
    topic_drift = Column(Float)

    # Relationships
    meeting = relationship("Meeting", back_populates="topics")
    speaker_drifts = relationship("SpeakerDrift", back_populates="topic", cascade="all, delete-orphan")
    drift_segments = relationship("SpeakerDriftSegment", back_populates="topic", cascade="all, delete-orphan")

class SpeakerDrift(Base):
    __tablename__ = 'speaker_drifts'

    id = Column(Integer, primary_key=True)
    topic_id = Column(Integer, ForeignKey('topics.id'), nullable=False)
    meeting_id = Column(Integer, ForeignKey('meetings_ml.id'), nullable=False)
    meeting_title = Column(String(255), nullable=False)
    speaker_name = Column(String(255), nullable=False)
    speaker_drift = Column(Float)

    # Relationships
    topic = relationship("Topic", back_populates="speaker_drifts")

class SpeakerContribution(Base):
    __tablename__ = 'speaker_contributions'

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey('meetings_ml.id'), nullable=False)
    meeting_title = Column(String(255), nullable=False)
    speaker_name = Column(String(255), nullable=False)
    contribution_percent = Column(Float)
    total_words = Column(Integer)
    total_speakers = Column(Integer)

    # Relationships
    meeting = relationship("Meeting", back_populates="speaker_contributions")

class SpeakerTransition(Base):
    __tablename__ = 'speaker_transitions'

    id = Column(Integer, primary_key=True)
    meeting_id = Column(Integer, ForeignKey('meetings_ml.id'), nullable=False)
    meeting_title = Column(String(255), nullable=False)
    from_speaker = Column(String(255), nullable=False)
    to_speaker = Column(String(255), nullable=False)
    transition_smoothness = Column(Float)
    sentiment = Column(String(50))

    # Relationships
    meeting = relationship("Meeting", back_populates="speaker_transitions")

class SpeakerDriftSegment(Base):
    __tablename__ = 'speaker_drift_segments'

    id = Column(Integer, primary_key=True)
    topic_id = Column(Integer, ForeignKey('topics.id'), nullable=False)
    meeting_id = Column(Integer, ForeignKey('meetings_ml.id'), nullable=False)
    meeting_title = Column(String(255), nullable=False)
    speaker_name = Column(String(255), nullable=False)
    start_time = Column(String(50), nullable=False)  # Format: HH:MM:SS.mmm
    end_time = Column(String(50), nullable=False)    # Format: HH:MM:SS.mmm
    drift = Column(Float)
    text = Column(Text)

    # Relationships
    topic = relationship("Topic", back_populates="drift_segments")

def create_tables():
    """Drop and recreate specific tables in the database."""
    try:
        # Drop only our specific tables with CASCADE using PostgreSQL syntax
        tables_to_drop = [
            'meetings_ml',
            'topics',
            'speaker_drifts',
            'speaker_contributions',
            'speaker_transitions',
            'speaker_drift_segments'
        ]
        
        with engine.connect() as conn:
            for table in tables_to_drop:
                conn.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
            conn.commit()
        print("Dropped existing tables")
        
        # Create new tables with correct schema
        Base.metadata.create_all(engine)
        print("Created new tables successfully!")
    except Exception as e:
        print(f"Error managing database tables: {str(e)}")
        raise

if __name__ == "__main__":
    create_tables() 