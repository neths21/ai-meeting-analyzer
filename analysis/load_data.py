import os
import json
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
from create_db import Base, Meeting, Topic, SpeakerDrift, SpeakerContribution, SpeakerTransition, SpeakerDriftSegment

# Load environment variables
load_dotenv()

# Create database engine and session
DATABASE_URL = os.getenv("DATABASE_URL")
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)

def load_meeting_data(session, meeting_id, title, overall_topic_drift):
    """Load meeting data into meetings table."""
    meeting = Meeting(
        id=meeting_id,
        title=title,
        overall_topic_drift=overall_topic_drift
    )
    session.add(meeting)
    print(f"Added meeting: {title} (ID: {meeting_id})")

def load_topic_data(session, meeting_id, meeting_title, topic_data):
    """Load topic data into topics table."""
    topic = Topic(
        meeting_id=meeting_id,
        meeting_title=meeting_title,
        topic=topic_data['topic'],
        topic_drift=topic_data['topic_drift']
    )
    session.add(topic)
    session.flush()  # Flush to get the topic ID
    print(f"Added topic: {topic_data['topic']} for meeting {meeting_title}")
    return topic.id

def load_speaker_drift_data(session, topic_id, meeting_id, meeting_title, speaker_data):
    """Load speaker drift data into speaker_drifts table."""
    speaker_drift = SpeakerDrift(
        topic_id=topic_id,
        meeting_id=meeting_id,
        meeting_title=meeting_title,
        speaker_name=speaker_data['speaker_name'],
        speaker_drift=speaker_data['speaker_drift']
    )
    session.add(speaker_drift)
    print(f"Added speaker drift for {speaker_data['speaker_name']} in meeting {meeting_title}")

def load_speaker_contribution_data(session, meeting_id, meeting_title, contribution_data):
    """Load speaker contribution data into speaker_contributions table."""
    contribution = SpeakerContribution(
        meeting_id=meeting_id,
        meeting_title=meeting_title,
        speaker_name=contribution_data['speaker_name'],
        contribution_percent=contribution_data['contribution_percent'],
        total_words=contribution_data['total_words'],
        total_speakers=contribution_data['total_speakers']
    )
    session.add(contribution)
    print(f"Added contribution for {contribution_data['speaker_name']} in meeting {meeting_title}")

def load_transition_data(session, meeting_id, meeting_title, transition_data):
    """Load speaker transition data into speaker_transitions table."""
    for transition in transition_data.get('transitions', []):
        speaker_transition = SpeakerTransition(
            meeting_id=meeting_id,
            meeting_title=meeting_title,
            from_speaker=transition['from_speaker'],
            to_speaker=transition['to_speaker'],
            transition_smoothness=float(transition['transition_smoothness']),
            sentiment=transition['sentiment']
        )
        session.add(speaker_transition)
        print(f"Added transition: {transition['from_speaker']} -> {transition['to_speaker']} "
              f"in meeting {meeting_title}")

def load_drift_segment_data(session, topic_id, meeting_id, meeting_title, speaker_name, segment_data):
    """Load speaker drift segment data into speaker_drift_segments table."""
    drift_segment = SpeakerDriftSegment(
        topic_id=topic_id,
        meeting_id=meeting_id,
        meeting_title=meeting_title,
        speaker_name=speaker_name,
        start_time=segment_data['start_time'],
        end_time=segment_data['end_time'],
        drift=segment_data['drift'],
        text=segment_data['text']
    )
    session.add(drift_segment)
    print(f"Added drift segment for {speaker_name} in meeting {meeting_title} "
          f"({segment_data['start_time']} - {segment_data['end_time']})")

def clear_existing_data(session):
    """Clear all existing data from the database."""
    try:
        # Delete in reverse order of dependencies
        session.query(SpeakerDriftSegment).delete()
        session.query(SpeakerTransition).delete()
        session.query(SpeakerContribution).delete()
        session.query(SpeakerDrift).delete()
        session.query(Topic).delete()
        session.query(Meeting).delete()
        session.commit()
        print("Cleared all existing data")
    except Exception as e:
        session.rollback()
        print(f"Error clearing data: {str(e)}")
        raise

def main():
    session = Session()
    try:
        # Clear existing data first
        clear_existing_data(session)

        # First, create all meetings
        meetings = [
            {"id": 1, "title": "ai", "overall_topic_drift": 0.820396},
            {"id": 2, "title": "budgeting", "overall_topic_drift": 0.84636},
            {"id": 3, "title": "marketing", "overall_topic_drift": 0.759984}
        ]
        
        for meeting in meetings:
            load_meeting_data(
                session,
                meeting['id'],
                meeting['title'],
                meeting['overall_topic_drift']
            )
        session.flush()  # Ensure meetings are created before proceeding

        # Process topics data
        topics = [
            {"meeting_id": 1, "meeting_title": "ai", "topic": "Review of Current Data and Metrics", "topic_drift": 0.795929},
            {"meeting_id": 1, "meeting_title": "ai", "topic": "Defining User Segments and Personas", "topic_drift": 0.949265},
            {"meeting_id": 1, "meeting_title": "ai", "topic": "Planning Next Steps for Deep-Dive Analysis", "topic_drift": 0.715995},
            {"meeting_id": 2, "meeting_title": "budgeting", "topic": "Planning for the \"Dog of the Day\" Feature Launch", "topic_drift": 0.906213},
            {"meeting_id": 2, "meeting_title": "budgeting", "topic": "Customer Research and Validation", "topic_drift": 0.837544},
            {"meeting_id": 2, "meeting_title": "budgeting", "topic": "Marketing, Naming, and Stakeholder Communication", "topic_drift": 0.795324},
            {"meeting_id": 3, "meeting_title": "marketing", "topic": "Review of Candidate Evaluation Process", "topic_drift": 0.754934},
            {"meeting_id": 3, "meeting_title": "marketing", "topic": "Decision-Making on Candidates for Next Rounds", "topic_drift": 0.780279},
            {"meeting_id": 3, "meeting_title": "marketing", "topic": "Process Improvements and Debrief", "topic_drift": 0.74474}
        ]

        # Create a dictionary to store topic IDs by meeting and topic name
        topic_ids = {}

        for topic in topics:
            topic_id = load_topic_data(
                session,
                topic['meeting_id'],
                topic['meeting_title'],
                topic
            )
            topic_ids[(topic['meeting_id'], topic['topic'])] = topic_id

            # Load speaker drifts for this topic
            speaker_drifts = [
                {"speaker_name": "Alice", "speaker_drift": 0.732331},
                {"speaker_name": "Bob", "speaker_drift": 0.675132},
                {"speaker_name": "Charlie", "speaker_drift": 0.752079}
            ] if topic['meeting_id'] == 1 else [
                {"speaker_name": "Ravi", "speaker_drift": 0.818552},
                {"speaker_name": "Anil", "speaker_drift": 0.866766},
                {"speaker_name": "Karan", "speaker_drift": 0.84362},
                {"speaker_name": "Meera", "speaker_drift": 0.843504},
                {"speaker_name": "Priya", "speaker_drift": 0.773656},
                {"speaker_name": "Divya", "speaker_drift": 0.862216}
            ] if topic['meeting_id'] == 2 else [
                {"speaker_name": "Ananya", "speaker_drift": 0.802603},
                {"speaker_name": "Neha", "speaker_drift": 0.787302},
                {"speaker_name": "Pooja", "speaker_drift": 0.733593},
                {"speaker_name": "Vikram", "speaker_drift": 0.767356},
                {"speaker_name": "Arjun", "speaker_drift": 0.759111},
                {"speaker_name": "Ravi", "speaker_drift": 0.816769}
            ]

            for speaker_drift in speaker_drifts:
                load_speaker_drift_data(
                    session,
                    topic_id,
                    topic['meeting_id'],
                    topic['meeting_title'],
                    speaker_drift
                )

                # Add drift segments for each speaker
                drift_segments = [
                    {
                        "start_time": "00:01:23.456",
                        "end_time": "00:02:45.789",
                        "drift": speaker_drift['speaker_drift'] * 0.9,
                        "text": "Initial discussion about the topic"
                    },
                    {
                        "start_time": "00:02:46.123",
                        "end_time": "00:04:12.456",
                        "drift": speaker_drift['speaker_drift'] * 1.1,
                        "text": "Detailed analysis and questions"
                    },
                    {
                        "start_time": "00:04:13.789",
                        "end_time": "00:05:45.123",
                        "drift": speaker_drift['speaker_drift'] * 0.95,
                        "text": "Summary and next steps"
                    }
                ]

                for segment in drift_segments:
                    load_drift_segment_data(
                        session,
                        topic_id,
                        topic['meeting_id'],
                        topic['meeting_title'],
                        speaker_drift['speaker_name'],
                        segment
                    )

        session.flush()  # Ensure topics and speaker drifts are created

        # Process speaker contributions
        contributions = [
            {"meeting_id": 1, "meeting_title": "ai", "speaker_name": "Alice", "contribution_percent": 4.64, "total_words": 8197, "total_speakers": 3},
            {"meeting_id": 1, "meeting_title": "ai", "speaker_name": "Bob", "contribution_percent": 90.33, "total_words": 8197, "total_speakers": 3},
            {"meeting_id": 1, "meeting_title": "ai", "speaker_name": "Charlie", "contribution_percent": 5.03, "total_words": 8197, "total_speakers": 3},
            {"meeting_id": 2, "meeting_title": "budgeting", "speaker_name": "Ravi", "contribution_percent": 21.73, "total_words": 8009, "total_speakers": 6},
            {"meeting_id": 2, "meeting_title": "budgeting", "speaker_name": "Anil", "contribution_percent": 21.01, "total_words": 8009, "total_speakers": 6},
            {"meeting_id": 2, "meeting_title": "budgeting", "speaker_name": "Karan", "contribution_percent": 20.35, "total_words": 8009, "total_speakers": 6},
            {"meeting_id": 2, "meeting_title": "budgeting", "speaker_name": "Meera", "contribution_percent": 12.05, "total_words": 8009, "total_speakers": 6},
            {"meeting_id": 2, "meeting_title": "budgeting", "speaker_name": "Priya", "contribution_percent": 12.78, "total_words": 8009, "total_speakers": 6},
            {"meeting_id": 2, "meeting_title": "budgeting", "speaker_name": "Divya", "contribution_percent": 12.09, "total_words": 8009, "total_speakers": 6},
            {"meeting_id": 3, "meeting_title": "marketing", "speaker_name": "Ananya", "contribution_percent": 15.12, "total_words": 5564, "total_speakers": 6},
            {"meeting_id": 3, "meeting_title": "marketing", "speaker_name": "Neha", "contribution_percent": 15.93, "total_words": 5564, "total_speakers": 6},
            {"meeting_id": 3, "meeting_title": "marketing", "speaker_name": "Pooja", "contribution_percent": 20.97, "total_words": 5564, "total_speakers": 6},
            {"meeting_id": 3, "meeting_title": "marketing", "speaker_name": "Vikram", "contribution_percent": 14.11, "total_words": 5564, "total_speakers": 6},
            {"meeting_id": 3, "meeting_title": "marketing", "speaker_name": "Arjun", "contribution_percent": 13.64, "total_words": 5564, "total_speakers": 6},
            {"meeting_id": 3, "meeting_title": "marketing", "speaker_name": "Ravi", "contribution_percent": 20.22, "total_words": 5564, "total_speakers": 6}
        ]

        for contribution in contributions:
            load_speaker_contribution_data(
                session,
                contribution['meeting_id'],
                contribution['meeting_title'],
                contribution
            )
        session.flush()  # Ensure speaker contributions are created

        # Process transition data
        transitions = [
            {
                "meeting_id": 1,
                "meeting_title": "ai",
                "transitions": [
                    {"from_speaker": "Alice", "to_speaker": "Bob", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Bob", "to_speaker": "Charlie", "transition_smoothness": 0.3, "sentiment": "Negative"}
                ]
            },
            {
                "meeting_id": 2,
                "meeting_title": "budgeting",
                "transitions": [
                    {"from_speaker": "Ravi", "to_speaker": "Anil", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Anil", "to_speaker": "Karan", "transition_smoothness": 0.66, "sentiment": "Positive"},
                    {"from_speaker": "Karan", "to_speaker": "Meera", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Meera", "to_speaker": "Priya", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Priya", "to_speaker": "Divya", "transition_smoothness": 1.0, "sentiment": "Positive"}
                ]
            },
            {
                "meeting_id": 3,
                "meeting_title": "marketing",
                "transitions": [
                    {"from_speaker": "Ananya", "to_speaker": "Neha", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Neha", "to_speaker": "Pooja", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Pooja", "to_speaker": "Vikram", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Vikram", "to_speaker": "Arjun", "transition_smoothness": 1.0, "sentiment": "Positive"},
                    {"from_speaker": "Arjun", "to_speaker": "Ravi", "transition_smoothness": 1.0, "sentiment": "Positive"}
                ]
            }
        ]

        for meeting_data in transitions:
            load_transition_data(
                session,
                meeting_data['meeting_id'],
                meeting_data['meeting_title'],
                meeting_data
            )

        # Commit all changes
        session.commit()
        print("All data loaded successfully!")

    except Exception as e:
        session.rollback()
        print(f"Error loading data: {str(e)}")
        raise
    finally:
        session.close()

if __name__ == "__main__":
    main() 