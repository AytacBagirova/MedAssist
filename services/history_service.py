import uuid
from datetime import datetime
from collections import Counter
from google.cloud.firestore_v1 import SERVER_TIMESTAMP
from database.firebase_config import db
from database.schema import SYMPTOM_HISTORY_COL, HistoryFields
import pytz

BAKU_TZ = pytz.timezone("Asia/Baku")


def save_symptom_history(user_id, simptomlar, elave_metn, yas, cins,
                         diaqnozlar, tecilik, tovsiye, ixtisas) -> dict:
    try:
        hid  = str(uuid.uuid4())
        data = {
            HistoryFields.ID: hid, HistoryFields.USER_ID: user_id,
            HistoryFields.SIMPTOMLAR: simptomlar, HistoryFields.ELAVE_METN: elave_metn,
            HistoryFields.YAS: yas, HistoryFields.CİNS: cins,
            HistoryFields.DIAQNOZLAR: diaqnozlar, HistoryFields.TECILIK: tecilik,
            HistoryFields.TOVSIYE: tovsiye, HistoryFields.IXTISAS: ixtisas,
            HistoryFields.TARIX: SERVER_TIMESTAMP,
        }
        db.collection(SYMPTOM_HISTORY_COL).document(hid).set(data)
        return {"success": True, "history_id": hid}
    except Exception as e:
        return {"success": False, "error": str(e)}


def get_user_history(user_id: str, limit: int = 50) -> list:
    try:
        result = []
        for doc in db.collection(SYMPTOM_HISTORY_COL)\
                     .where(HistoryFields.USER_ID, "==", user_id).limit(limit).stream():
            d = doc.to_dict(); d["doc_id"] = doc.id; result.append(d)
        result.sort(key=lambda x: x.get("tarix") or "", reverse=True)
        return result
    except Exception:
        return []


def get_history_summary(user_id: str) -> dict:
    try:
        records = get_user_history(user_id, limit=200)
        if not records:
            return _empty()
        now    = datetime.now(BAKU_TZ)
        bu_ay  = sum(1 for r in records if _this_month(r.get("tarix"), now))
        all_s  = [s for r in records for s in r.get(HistoryFields.SIMPTOMLAR, [])]
        top_s  = Counter(all_s).most_common(5)
        tec_s  = Counter(r.get(HistoryFields.TECILIK,"hekim") for r in records)
        warnings = []
        this_m_s = [s for r in records if _this_month(r.get("tarix"), now)
                    for s in r.get(HistoryFields.SIMPTOMLAR,[])]
        for s, c in Counter(this_m_s).most_common(3):
            if c >= 3:
                warnings.append(f"Bu ay '{s}' simptomu {c} dəfə qeydə alındı. Həkimə müraciət edin.")
        return {
            "umumi_muraciet": len(records), "bu_ay": bu_ay,
            "en_cox_simptomlar": top_s, "tecilik_sayi": dict(tec_s),
            "son_muraciet_tarixi": records[0].get("tarix") if records else None,
            "xeberdarliqlar": warnings,
        }
    except Exception:
        return _empty()


def get_monthly_chart_data(user_id: str) -> list:
    try:
        from dateutil.relativedelta import relativedelta
        records = get_user_history(user_id, limit=200)
        mc      = Counter()
        for r in records:
            ts = r.get("tarix")
            if ts:
                dt = ts.to_datetime(BAKU_TZ) if hasattr(ts,"to_datetime") else ts
                mc[dt.strftime("%m.%Y")] += 1
        now, result = datetime.now(BAKU_TZ), []
        months = ["","Yanvar","Fevral","Mart","Aprel","May","İyun",
                  "İyul","Avqust","Sentyabr","Oktyabr","Noyabr","Dekabr"]
        for i in range(5,-1,-1):
            p = now - relativedelta(months=i)
            result.append({"ay": f"{months[p.month]} {p.year}", "sayi": mc.get(p.strftime("%m.%Y"),0)})
        return result
    except Exception:
        return []


def _this_month(ts, now) -> bool:
    if not ts: return False
    try:
        dt = ts.to_datetime(BAKU_TZ) if hasattr(ts,"to_datetime") else ts
        return dt.month == now.month and dt.year == now.year
    except Exception:
        return False


def _empty() -> dict:
    return {"umumi_muraciet":0,"bu_ay":0,"en_cox_simptomlar":[],
            "tecilik_sayi":{},"son_muraciet_tarixi":None,"xeberdarliqlar":[]}