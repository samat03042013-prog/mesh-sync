import asyncio, json, os
from datetime import datetime, timedelta
from octodiary.apis import AsyncMobileAPI
from octodiary.urls import Systems

DAYS = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]

async def main():
    api = AsyncMobileAPI(system=Systems.MYSCHOOL)
    api.token = os.environ["MESH_TOKEN"]
    profile = await api.get_users_profile_info()
    st = profile.children[0]

    grades = {}
    marks = await api.get_marks(st.id, profile.profile.id, (datetime.now() - timedelta(days=90)).date(), datetime.now().date())
    for m in marks.payload:
        grades.setdefault(m.subject_name, []).append(int(m.value))

    lessons = {d: [] for d in DAYS[:6]}
    mon = datetime.now().date() - timedelta(days=datetime.now().weekday())
    events = await api.get_events(st.contingent_guid, "student", mon, mon + timedelta(days=5))
    for item in events.response:
        if item.type == "LESSON" and item.subject_name:
            d_name = DAYS[item.start_at.weekday()]
            if d_name in lessons:
                hw = "; ".join(item.homework.descriptions) if item.homework and item.homework.descriptions else ""
                lessons[d_name].append({
                    "subject": item.subject_name,
                    "time": item.start_at.strftime("%H:%M"),
                    "hw": hw,
                    "done": False
                })

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": datetime.now().strftime("%d.%m %H:%M"), "lessons": lessons, "grades": grades}, f, ensure_ascii=False)

asyncio.run(main())
