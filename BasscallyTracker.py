from pathlib import Path
import json, csv
from datetime import date, datetime, timedelta
from collections import Counter
from textwrap import dedent

DATA_FILE = Path(__file__).with_name("sessions.json")

def load_data(path=DATA_FILE):
    if path.exists():
        try:
            return json.loads(path.read_text())
        except json.JSONDecodeError:
            print("Corrupted data file. Starting fresh.")
            return []
    return []

def save_data(sessions, path=DATA_FILE):
    path.write_text(json.dumps(sessions, indent=2))

def next_id(sessions):
    return (max((s.get("id", 0) for s in sessions), default=0) + 1)

def parse_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except Exception:
        return None

def monday_of_week(d):
    return d - timedelta(days=d.weekday())

def add_session(sessions, sess_date=None, minutes=None, focus=None, rating=None, notes=None):
    if sess_date is None:
        sess_date = date.today()
    elif isinstance(sess_date, str):
        pd = parse_date(sess_date)
        if not pd:
            raise ValueError("Invalid date format (use YYYY-MM-DD)")
        sess_date = pd
    sess = {
        "id": next_id(sessions),
        "date": sess_date.isoformat(),
        "minutes": int(minutes),
        "focus": (focus or "Unspecified").strip(),
        "rating": int(rating),
        "notes": (notes or "").strip()
    }
    sessions.append(sess)
    return sess

def stats(sessions):
    total_minutes = sum(s["minutes"] for s in sessions)
    total_sessions = len(sessions)
    avg_rating = round(sum(s["rating"] for s in sessions) / total_sessions, 2) if total_sessions else 0.0
    today = date.today()
    monday = monday_of_week(today)
    minutes_this_week = sum(s["minutes"] for s in sessions if parse_date(s["date"]) >= monday)
    focus_counts = Counter(s["focus"] for s in sessions)
    top_focus = focus_counts.most_common(3)
    practiced_dates = set(parse_date(s["date"]) for s in sessions)
    streak = 0
    d = today
    while d in practiced_dates:
        streak += 1
        d -= timedelta(days=1)
    return {
        "total_minutes": total_minutes,
        "total_sessions": total_sessions,
        "avg_rating": avg_rating,
        "minutes_this_week": minutes_this_week,
        "top_focus": top_focus,
        "streak_days": streak
    }

def print_menu():
    print(dedent("""
    === Basscally Practice Tracker ===
    1) Add practice session
    2) List sessions
    3) View stats
    4) Export to CSV
    5) Delete a session
    0) Exit
    """).strip())

def list_sessions_cli(sessions):
    if not sessions:
        print("No sessions yet. Add one!")
        return
    print(f"{'ID':>3}  {'Date':<10}  {'Min':>4}  {'Focus':<12}  {'Rate':>4}  Notes")
    print("-"*60)
    for s in sorted(sessions, key=lambda x: x['date'], reverse=True):
        print(f"{s['id']:>3}  {s['date']:<10}  {s['minutes']:>4}  {s['focus']:<12}  {s['rating']:>4}  {s['notes']}")

def export_csv(sessions, path='sessions.csv'):
    if not sessions:
        print("Nothing to export.")
        return
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=["id","date","minutes","focus","rating","notes"])
        writer.writeheader()
        writer.writerows(sessions)
    print(f"Exported {len(sessions)} sessions to {path}")

def delete_session(sessions, id_):
    idx = next((i for i, s in enumerate(sessions) if s['id'] == id_), None)
    if idx is None:
        print("Not found.")
        return False
    sessions.pop(idx)
    return True

def run_cli():
    sessions = load_data()
    while True:
        print_menu()
        choice = input("Choose: ").strip()
        if choice == "1":
            d = input("Date (YYYY-MM-DD) or blank for today: ").strip()
            if not d:
                d = date.today().isoformat()
            try:
                m = int(input("Minutes practiced: ").strip())
                f = input("Focus area (e.g., Scales, Groove, Technique, Repertoire, Ear): ").strip()
                r = int(input("Rating 1-5: ").strip())
                n = input("Notes (optional): ").strip()
                sess = add_session(sessions, d, m, f, r, n)
                save_data(sessions)
                print(f"Saved session #{sess['id']}")
            except Exception as e:
                print(f"Error: {e}")
        elif choice == "2":
            list_sessions_cli(sessions)
        elif choice == "3":
            st = stats(sessions)
            print(dedent(f"""
            Total sessions: {st['total_sessions']}
            Total minutes: {st['total_minutes']}
            Minutes this week: {st['minutes_this_week']}
            Average rating: {st['avg_rating']}
            Current daily streak: {st['streak_days']} day(s)
            Top focus areas: {', '.join(f"{k} ({v})" for k,v in st['top_focus']) or 'N/A'}
            """).strip())
        elif choice == "4":
            export_csv(sessions)
        elif choice == "5":
            try:
                id_ = int(input("Enter session ID to delete: ").strip())
            except:
                print("Invalid ID.")
                continue
            if delete_session(sessions, id_):
                save_data(sessions)
                print("Deleted.")
        elif choice == "0":
            print("Bye! Keep grooving 🎸")
            break
        else:
            print("Invalid choice.")

if __name__ == "__main__":
    run_cli()
