import asyncio, json, os, aiohttp
from datetime import datetime, timedelta

DAYS = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]
BASE = "https://" + "ms-edu." + "tatar.ru"

async def main():
    token = os.environ["MESH_TOKEN"].strip()
    headers = {
        "Authorization": f"Bearer {token}",
        "Auth-Token": token,
        "x-mes-subsystem": "familyweb",
        "User-Agent": "Mozilla/5.0"
    }

    async with aiohttp.ClientSession(headers=headers, timeout=aiohttp.ClientTimeout(total=40)) as session:
        async with session.get(f"{BASE}/acl/api/users/profile_info") as r:
            r.raise_for_status()
            prof = await r.json()

        st = prof["children"][0]
        st_id = st["id"]
        prof_id = prof["profile"]["id"]

        d_from = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
        d_to = datetime.now().strftime("%Y-%m-%d")
        grades = {}
        async with session.get(f"{BASE}/core/family/mobile/v1/marks?student_id={st_id}&from={d_from}&to={d_to}", headers={"profile-id": str(prof_id)}) as r:
            if r.status == 200:
                m_data = await r.json()
                for m in m_data.get("payload", []):
                    grades.setdefault(m["subject_name"], []).append(int(m["value"]))

        lessons = {d: [] for d in DAYS[:6]}
        mon = datetime.now().date() - timedelta(days=datetime.now().weekday())
        sun = mon + timedelta(days=5)
        url_ev = f"{BASE}/api/family/web/v1/schedule?student_id={st_id}&dates={mon},{sun}"
        async with session.get(url_ev, headers={"profile-id": str(prof_id)}) as r:
            if r.status == 200:
                ev_data = await r.json()
                for day_obj in ev_data.get("activities", []):
                    dt = datetime.strptime(day_obj["date"], "%Y-%m-%d")
                    d_name = DAYS[dt.weekday()]
                    if d_name in lessons:
                        for act in day_obj.get("lessons", []):
                            hw_list = [h.get("description", "") for h in act.get("homework", []) if h.get("description")]
                            lessons[d_name].append({
                                "subject": act.get("subject_name", "Урок"),
                                "time": f"{act.get('begin_time', '')} – {act.get('end_time', '')}",
                                "hw": "; ".join(hw_list),
                                "done": False
                            })

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump({"updated_at": datetime.now().strftime("%d.%m %H:%M"), "lessons": lessons, "grades": grades}, f, ensure_ascii=False)

asyncio.run(main())
