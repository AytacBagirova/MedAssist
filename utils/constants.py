AZERBAIJAN_CITIES = [
    "Bakı", "Gəncə", "Sumqayıt", "Mingəçevir", "Naxçıvan",
    "Lənkəran", "Şirvan", "Yevlax", "Xankəndi", "Şuşa",
]

BAKU_DISTRICTS = [
    "Binəqədi", "Xəzər", "Xətai", "Nərimanov", "Nəsimi",
    "Nizami", "Qaradağ", "Sabunçu", "Səbail", "Suraxanı",
    "Yasamal", "Abşeron", "Pirəkəşkül",
]

MEDICAL_SPECIALTIES = {
    "Ümumi praktika":     "general practice",
    "Kardiologiya":       "cardiology",
    "Nevrologiya":        "neurology",
    "Qastroentorologiya": "gastroenterology",
    "Pulmonologiya":      "pulmonology",
    "Ortopediya":         "orthopedics",
    "Dərmatologiya":      "dermatology",
    "Oftalmologiya":      "ophthalmology",
    "Urologiya":          "urology",
    "Ginekologiya":       "gynecology",
    "Endokrinologiya":    "endocrinology",
    "Psixiatriya":        "psychiatry",
    "Pediatriya":         "pediatrics",
    "Cərrahiyyə":         "surgery",
    "Onkologiya":         "oncology",
}

GENDER_OPTIONS       = ["Kişi", "Qadın"]
GENDER_INFERMEDICA   = {"Kişi": "male", "Qadın": "female"}

URGENCY_LEVELS = {
    "tecili": {
        "label": "TƏCİLİ — Dərhal həkimə müraciət edin!",
        "color": "#E24B4A", "bg": "#FCEBEB", "emoji": "🔴",
    },
    "hekim": {
        "label": "Bu həftə həkimə müraciət tövsiyə edilir",
        "color": "#BA7517", "bg": "#FAEEDA", "emoji": "🟡",
    },
    "ev": {
        "label": "Ev müalicəsi ilə keçinə bilər",
        "color": "#3B6D11", "bg": "#EAF3DE", "emoji": "🟢",
    },
}

COMMON_SYMPTOMS_AZ = [
    "Baş ağrısı", "Qızdırma", "Öskürək", "Boğaz ağrısı",
    "Ürəkbulanma", "Qusma", "Qarın ağrısı", "İshal",
    "Sinə ağrısı", "Nəfəs darlığı", "Əl-ayaq şişkinliyi",
    "Bel ağrısı", "Oynaqlarda ağrı", "Yorğunluq", "Başgicəllənmə",
    "İştahsızlıq", "Ürək döyüntüsü", "Görmə pozuntusu",
    "Dəri döküntüsü", "Sidik ifrazında problem", "Yuxusuzluq",
    "Qan təzyiqinin yüksəlməsi", "Həzm pozuntusu",
]

WEEKDAYS_AZ = {
    "bazar_ertesi": "Bazar ertəsi",
    "cerse":        "Çərşənbə axşamı",
    "cersebe":      "Çərşənbə",
    "cemse":        "Cümə axşamı",
    "cume":         "Cümə",
    "senbe":        "Şənbə",
    "bazar":        "Bazar",
}

APPOINTMENT_STATUSES = {
    "gozlenir":   "Gözlənilir",
    "tesdiq":     "Təsdiqləndi",
    "legv":       "Ləğv edildi",
    "tamamlandi": "Tamamlandı",
}

GEMINI_MODEL     = "gemini-2.5-flash-lite"
MAX_CHAT_HISTORY = 20
MAX_SYMPTOMS     = 10