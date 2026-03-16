import os
import psycopg2
from dotenv import load_dotenv
from datetime import timedelta
from collections import defaultdict
import traceback
import google.generativeai as genai

# ─── 1. Load environment variables ─────────────────────────────────────────────
load_dotenv()
DATABASE_URL   = os.getenv("DATABASE_URL")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# ─── 2. Configure Gemini (Flash model) ────────────────────────────────────────
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("models/gemini-1.5-flash")

# ─── 3. Fetch all non-live transcripts (and existing summaries/agendas) ───────
try:
    conn = psycopg2.connect(DATABASE_URL)
    cur  = conn.cursor()
    cur.execute("""
        SELECT 
            m.id          AS meeting_id,
            m.title       AS meeting_title,
            m.summary     AS meeting_summary,
            m.agenda      AS stored_agenda,
            u.full_name   AS speaker,
            t.text,
            t.timestamp,
            t.live
        FROM transcription_entries t
        JOIN users u ON t.user_id    = u.id
        JOIN meetings m ON t.meeting_id = m.id
        WHERE t.live = FALSE
        ORDER BY m.id, t.timestamp;
    """)
    rows = cur.fetchall()
    cur.close()
except Exception as db_err:
    print(f"❌ Error fetching transcripts: {db_err}")
    raise

# ─── 4. Organize transcripts by meeting_id ────────────────────────────────────
segment_duration = timedelta(seconds=5)
meetings = defaultdict(lambda: {
    "transcript_lines": [],    # List of (speaker, text)
    "segment_datetimes": [],   # List of datetime objects
    "agenda":           None,
    "title":            None,
    "summary":          None
})

for meeting_id, title, summary, agenda, speaker, text, timestamp, live in rows:
    meetings[meeting_id]["segment_datetimes"].append(timestamp)
    meetings[meeting_id]["transcript_lines"].append((speaker, text.strip()))
    meetings[meeting_id]["title"]   = title
    meetings[meeting_id]["agenda"]  = agenda
    meetings[meeting_id]["summary"] = summary

print(f"DEBUG: Loaded transcripts for {len(meetings)} meetings.")

# ─── 5. Helper: Clean an agenda topic string ──────────────────────────────────
def clean_topic(topic: str) -> str:
    """
    Remove leading/trailing asterisks, bullets, dots, or colons from a topic string,
    and strip any excess whitespace. Example: "* Topic Name.:" → "Topic Name"
    """
    if not topic:
        return ""
    topic = topic.replace("*", "").replace("•", "").strip()
    while topic.endswith((".", ":", "…")):
        topic = topic[:-1].strip()
    return " ".join(topic.split())

# ─── 6. Helper: Check if stored agenda is meaningful ──────────────────────────
def has_meaningful_agenda(txt) -> bool:
    """
    Return True if txt is a non-empty string or non-empty list,
    and after stripping bullets/whitespace, there is actual content.
    """
    if not txt:
        return False
    if isinstance(txt, list):
        for line in txt:
            if line and line.strip("•- ").strip():
                return True
        return False
    if isinstance(txt, str):
        cleaned = "".join(txt.split()).lstrip("•-")
        return bool(cleaned)
    return False

# ─── 7. Helper: Generate three bullet‐point agenda items via Gemini ───────────
def generate_agenda_from_text(text: str, meeting_id: int) -> list[str]:
    """
    Ask Gemini to generate exactly three concise bullet points summarizing the meeting.
    """
    try:
        prompt = (
            "You are given a meeting transcript or summary. Generate exactly three bullet points "
            "that summarize the main topics of the meeting.\n"
            "If the transcript is too short or lacks detail, you may rely on the provided summary instead.\n\n"
            f"Transcript or Summary:\n{text}\n\n"
            "*IMPORTANT:* Reply with three distinct lines, each a concise topic. "
            "Do NOT include numbering or extra punctuation."
        )
        response = model.generate_content(prompt)
        raw_lines = getattr(response, "text", "").strip().splitlines()
        cleaned   = [clean_topic(ln) for ln in raw_lines if ln.strip()]
        return cleaned[:3]
    except Exception as e:
        print(f"❌ Gemini error for meeting {meeting_id}: {e}")
        traceback.print_exc()
        return ["(Unable to generate agenda)"]

# ─── 8. Helper: Convert a timedelta into “MM:SS:cs” ───────────────────────────
def format_mmsscs(td: timedelta) -> str:
    """
    Convert a timedelta into "MM:SS:cs" where cs is two-digit centiseconds.
    """
    total_ms    = int(td.total_seconds() * 1000)
    total_cs    = total_ms // 10              # centiseconds
    minutes     = total_cs // 6000            # 6000 cs = 60 s
    seconds     = (total_cs % 6000) // 100     # 100 cs = 1 s
    centisec    = total_cs % 100
    return f"{minutes:02d}:{seconds:02d}:{centisec:02d}"

# ─── 9. Insert agenda and transcripts into the database ───────────────────────
try:
    cur = conn.cursor()

    for meeting_id, data in meetings.items():
        title              = data["title"] or ""
        stored_agenda      = data["agenda"]
        summary            = data["summary"] or ""
        raw_segments       = data["transcript_lines"]    # List of (speaker, text)
        segment_datetimes  = data["segment_datetimes"]   # List of datetime objects

        if not segment_datetimes:
            print(f"⚠️ No transcript segments for meeting {meeting_id}, skipping.")
            continue

        # 9.a Compute total duration of meeting: (last segment start + segment_duration) - first segment start
        first_dt = segment_datetimes[0]
        last_dt  = segment_datetimes[-1] + segment_duration
        total_duration_td = last_dt - first_dt
        total_ms = int(total_duration_td.total_seconds() * 1000)

        # 9.b Compute three time‐windows based on total_duration
        window_ms = total_ms / 3
        boundaries = [0, window_ms, 2 * window_ms, total_ms]

        # 9.c Build formatted transcript lines (with zero‐based offsets) for storage
        formatted_transcript_lines = []
        for i, (speaker, txt) in enumerate(raw_segments):
            offset_td = segment_datetimes[i] - first_dt
            start_str = format_mmsscs(offset_td)
            end_offset_td = (segment_datetimes[i] + segment_duration) - first_dt
            end_str = format_mmsscs(end_offset_td)
            formatted_transcript_lines.append(f"{speaker}: {start_str} --> {end_str} {txt}")

        combined_transcript = " ".join(formatted_transcript_lines)

        # 9.d Decide whether to generate a new agenda or use stored
        if not has_meaningful_agenda(stored_agenda):
            source_text = combined_transcript if len(combined_transcript) >= 200 else summary
            agenda_items = generate_agenda_from_text(source_text, meeting_id)
        else:
            if isinstance(stored_agenda, list):
                agenda_lines = stored_agenda
            else:
                agenda_lines = stored_agenda.splitlines()
            agenda_items = [clean_topic(line) for line in agenda_lines if line.strip()]

        # Filter out placeholder topics
        final_agenda = [
            item for item in agenda_items
            if item and "based on limited information" not in item.lower()
        ]

        if not final_agenda:
            print(f"⚠️ No valid agenda topics for meeting {meeting_id}, skipping.")
        else:
            num_topics = min(len(final_agenda), 3)
            for idx, topic in enumerate(final_agenda[:3]):
                # Compute start/end in milliseconds
                start_ms = round(boundaries[idx])
                end_ms   = round(boundaries[idx + 1])

                # Convert ms to timedelta, then to "MM:SS:cs"
                start_td = timedelta(milliseconds=start_ms)
                end_td   = timedelta(milliseconds=end_ms)
                start_time_str = format_mmsscs(start_td)
                end_time_str   = format_mmsscs(end_td)

                cur.execute("""
                    INSERT INTO agenda (meeting_id, topic, start_time, end_time)
                    VALUES (%s, %s, %s, %s)
                """, (meeting_id, topic, start_time_str, end_time_str))

        # 9.e Insert split transcript (if it exceeds MAX_CHARS)
        MAX_CHARS = 8000
        if len(combined_transcript) <= MAX_CHARS:
            transcript0 = combined_transcript
            transcript1 = None
        else:
            split_idx = combined_transcript[:MAX_CHARS].rfind(" ")
            transcript0 = combined_transcript[:split_idx].strip()
            transcript1 = combined_transcript[split_idx:].strip()

        cur.execute("""
            INSERT INTO transcripts (meeting_id, meeting_title, transcript0, transcript1)
            VALUES (%s, %s, %s, %s)
        """, (meeting_id, title, transcript0, transcript1))

    conn.commit()
    cur.close()
    conn.close()
    print("✅ Agenda and transcripts inserted successfully.")
except Exception as db_err:
    print(f"❌ Error writing to database: {db_err}")
    traceback.print_exc()
