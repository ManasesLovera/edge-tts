# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "edge-tts",
# ]
# ///
"""Generate localized audio samples for every available edge-tts voice."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from pathlib import Path

import edge_tts

BASE_DIR = Path(__file__).resolve().parent
AUDIO_DIR = BASE_DIR / "audio"
VOICES_JSON = BASE_DIR / "voices.json"
VOICES_JS = BASE_DIR / "voices-data.js"

CONCURRENCY = 8
MAX_RETRIES = 4

# Locale-specific overrides take precedence over language-code templates.
LOCALE_TEMPLATES: dict[str, str] = {
    "zh-HK": "你好，我叫 {name}。呢段係我把聲朗讀嘅示範。",
    "zh-TW": "你好，我的名字是 {name}。這是我朗讀時的聲音示範。",
    "zh-CN": "你好，我的名字是 {name}。这是我朗读时的声音示例。",
    "zh-CN-liaoning": "你好，我叫 {name}。这是我朗读时的声音示例。",
    "zh-CN-shaanxi": "你好，我叫 {name}。这是我朗读时的声音示例。",
    "iu-Cans-CA": "ᐊᐃ, ᐊᑎᒐ {name}. ᐅᓇ ᓂᐱᒐ ᐅᖃᓕᒫᖅᑎᓪᓗᖓ.",
    "iu-Latn-CA": "Ai, atiga {name}. Una nipiga uqalimaaqtillunga.",
    "pt-BR": "Olá, meu nome é {name}. Esta é uma amostra de como a minha voz soa ao ler em voz alta.",
    "pt-PT": "Olá, o meu nome é {name}. Esta é uma amostra de como a minha voz soa ao ler em voz alta.",
}

# Natural localized phrase: "Hello, my name is {name}. This is a sample of how my voice sounds when reading aloud."
LANG_TEMPLATES: dict[str, str] = {
    "af": "Hallo, my naam is {name}. Hierdie is 'n voorbeeld van hoe my stem klink wanneer ek hardop lees.",
    "am": "ሰላም፣ ስሜ {name} ይባላል። ይህ ድምፄ ሲያነብ እንዴት እንደሚሰማ የሚያሳይ ናሙና ነው።",
    "ar": "مرحبًا، اسمي {name}. هذه عينة توضح كيف يبدو صوتي عند القراءة بصوت عالٍ.",
    "az": "Salam, mənim adım {name}. Bu, ucadan oxuyarkən səsimin necə səsləndiyinə dair nümunədir.",
    "bg": "Здравейте, казвам се {name}. Това е пример как звучи гласът ми, когато чета на глас.",
    "bn": "নমস্কার, আমার নাম {name}। জোরে পড়লে আমার কণ্ঠস্বর কেমন শোনায়, এটি তার একটি নমুনা।",
    "bs": "Zdravo, zovem se {name}. Ovo je uzorak kako moj glas zvuči dok čitam naglas.",
    "ca": "Hola, em dic {name}. Aquesta és una mostra de com sona la meva veu quan llegeixo en veu alta.",
    "cs": "Ahoj, jmenuji se {name}. Toto je ukázka toho, jak zní můj hlas při čtení nahlas.",
    "cy": "Helo, fy enw i yw {name}. Dyma sampl o sut mae fy llais yn swnio wrth ddarllen yn uchel.",
    "da": "Hej, jeg hedder {name}. Dette er en prøve på, hvordan min stemme lyder, når jeg læser højt.",
    "de": "Hallo, mein Name ist {name}. Dies ist eine Hörprobe davon, wie meine Stimme beim Vorlesen klingt.",
    "el": "Γεια σας, με λένε {name}. Αυτό είναι ένα δείγμα του πώς ακούγεται η φωνή μου όταν διαβάζω δυνατά.",
    "en": "Hello, my name is {name}. This is a sample of how my voice sounds when reading aloud.",
    "es": "Hola, mi nombre es {name}. Esta es una muestra de cómo suena mi voz al leer en voz alta.",
    "et": "Tere, minu nimi on {name}. See on näidis sellest, kuidas minu hääl valjusti lugedes kõlab.",
    "fa": "سلام، نام من {name} است. این نمونه‌ای از صدای من هنگام بلند خواندن است.",
    "fi": "Hei, minun nimeni on {name}. Tämä on näyte siitä, miltä ääneni kuulostaa ääneen luettaessa.",
    "fil": "Kumusta, ang pangalan ko ay {name}. Ito ay isang halimbawa kung paano pakinggan ang aking boses kapag nagbabasa nang malakas.",
    "fr": "Bonjour, je m'appelle {name}. Voici un exemple du son de ma voix lorsque je lis à haute voix.",
    "ga": "Dia duit, is mise {name}. Seo sampla den chaoi a fhuaimeann mo ghuth agus mé ag léamh os ard.",
    "gl": "Ola, o meu nome é {name}. Esta é unha mostra de como soa a miña voz ao ler en voz alta.",
    "gu": "નમસ્તે, મારું નામ {name} છે. મોટેથી વાંચતી વખતે મારો અવાજ કેવો લાગે છે તેનો આ એક નમૂનો છે.",
    "he": "שלום, שמי {name}. זוהי דוגמה לאיך שהקול שלי נשמע כשאני קורא בקול רם.",
    "hi": "नमस्ते, मेरा नाम {name} है। यह एक नमूना है कि ज़ोर से पढ़ते समय मेरी आवाज़ कैसी सुनाई देती है।",
    "hr": "Bok, zovem se {name}. Ovo je uzorak kako moj glas zvuči dok čitam naglas.",
    "hu": "Szia, a nevem {name}. Ez egy minta arról, hogyan hangzik a hangom hangos felolvasás közben.",
    "id": "Halo, nama saya {name}. Ini adalah contoh bagaimana suara saya terdengar saat membaca dengan lantang.",
    "is": "Halló, ég heiti {name}. Þetta er sýnishorn af því hvernig röddin mín hljómar þegar ég les upphátt.",
    "it": "Ciao, mi chiamo {name}. Questo è un esempio di come suona la mia voce quando leggo ad alta voce.",
    "iu": "Ai, atiga {name}. Una nipiga uqalimaaqtillunga.",
    "ja": "こんにちは、私の名前は {name} です。これは声に出して読むときの、私の声のサンプルです。",
    "jv": "Halo, jenengku {name}. Iki conto kepiye swaraku keprungu nalika maca kanthi banter.",
    "ka": "გამარჯობა, ჩემი სახელია {name}. ეს არის ნიმუში იმისა, თუ როგორ ჟღერს ჩემი ხმა ხმამაღლა კითხვისას.",
    "kk": "Сәлем, менің атым {name}. Бұл дауыстап оқығанда менің дауысымның қалай естілетінінің үлгісі.",
    "km": "សួស្តី ខ្ញុំឈ្មោះ {name}។ នេះជាគំរូនៃសំឡេងរបស់ខ្ញុំនៅពេលអានឮៗ។",
    "kn": "ನಮಸ್ಕಾರ, ನನ್ನ ಹೆಸರು {name}. ಜೋರಾಗಿ ಓದುವಾಗ ನನ್ನ ಧ್ವನಿ ಹೇಗೆ ಕೇಳಿಸುತ್ತದೆ ಎಂಬುದಕ್ಕೆ ಇದು ಒಂದು ಮಾದರಿ.",
    "ko": "안녕하세요, 제 이름은 {name}입니다. 소리 내어 읽을 때 제 목소리가 어떻게 들리는지 보여주는 샘플입니다.",
    "lo": "ສະບາຍດີ, ຂ້ອຍຊື່ {name}. ນີ້ແມ່ນຕົວຢ່າງສຽງຂອງຂ້ອຍເວລາອ່ານອອກສຽງ.",
    "lt": "Labas, mano vardas yra {name}. Tai pavyzdys, kaip skamba mano balsas skaitant garsiai.",
    "lv": "Sveiki, mani sauc {name}. Šis ir paraugs tam, kā izklausās mana balss, lasot skaļi.",
    "mk": "Здраво, се викам {name}. Ова е пример како звучи мојот глас кога читам наглас.",
    "ml": "നമസ്കാരം, എന്റെ പേര് {name}. ഉറക്കെ വായിക്കുമ്പോൾ എന്റെ ശബ്ദം എങ്ങനെ കേൾക്കുമെന്ന് കാണിക്കുന്ന ഒരു മാതൃകയാണിത്.",
    "mn": "Сайн байна уу, намайг {name} гэдэг. Энэ бол чанга унших үед миний хоолой хэрхэн сонсогдохыг харуулсан жишээ юм.",
    "mr": "नमस्कार, माझं नाव {name} आहे. मोठ्याने वाचताना माझा आवाज कसा ऐकू येतो याचा हा एक नमुना आहे.",
    "ms": "Helo, nama saya {name}. Ini ialah contoh bagaimana suara saya kedengaran semasa membaca dengan kuat.",
    "mt": "Bonġu, jisimni {name}. Dan huwa kampjun ta' kif jinstema' leħni meta naqra b'leħen għoli.",
    "my": "မင်္ဂလာပါ၊ ကျွန်တော့်နာမည်က {name} ပါ။ ဒါက အသံထွက်ဖတ်တဲ့အခါ ကျွန်တော့်အသံ ဘယ်လိုကြားရလဲဆိုတဲ့ နမူနာပါ။",
    "nb": "Hei, jeg heter {name}. Dette er en prøve på hvordan stemmen min høres ut når jeg leser høyt.",
    "ne": "नमस्ते, मेरो नाम {name} हो। ठूलो स्वरमा पढ्दा मेरो आवाज कस्तो सुनिन्छ भन्ने यो एउटा नमुना हो।",
    "nl": "Hallo, mijn naam is {name}. Dit is een voorbeeld van hoe mijn stem klinkt wanneer ik hardop voorlees.",
    "pl": "Cześć, mam na imię {name}. To jest próbka tego, jak brzmi mój głos podczas czytania na głos.",
    "ps": "سلام، زما نوم {name} دی. دا زما د غږ یوه بېلګه ده چې په لوړ غږ لوستلو کې څنګه اورېدل کېږي.",
    "pt": "Olá, meu nome é {name}. Esta é uma amostra de como a minha voz soa ao ler em voz alta.",
    "ro": "Salut, numele meu este {name}. Aceasta este o mostră despre cum sună vocea mea când citesc cu voce tare.",
    "ru": "Привет, меня зовут {name}. Это пример того, как звучит мой голос при чтении вслух.",
    "si": "ආයුබෝවන්, මගේ නම {name}. හඬ නඟා කියවන විට මගේ කටහඬ ඇසෙන ආකාරය මෙයින් අසන්නට පුළුවන්.",
    "sk": "Ahoj, volám sa {name}. Toto je ukážka toho, ako znie môj hlas pri čítaní nahlas.",
    "sl": "Pozdravljeni, ime mi je {name}. To je vzorec, kako zveni moj glas pri glasnem branju.",
    "so": "Salaan, magacaygu waa {name}. Tani waa tusaale muujinaya sida codkaygu u dhawaaqo marka aan kor u akhrinayo.",
    "sq": "Përshëndetje, emri im është {name}. Ky është një shembull se si tingëllon zëri im kur lexoj me zë të lartë.",
    "sr": "Здраво, зовем се {name}. Ово је узорак како мој глас звучи док читам наглас.",
    "su": "Halo, nami abdi {name}. Ieu conto kumaha sora abdi kadéngéna nalika maca tarik.",
    "sv": "Hej, jag heter {name}. Det här är ett exempel på hur min röst låter när jag läser högt.",
    "sw": "Habari, jina langu ni {name}. Hii ni sampuli ya jinsi sauti yangu inavyosikika ninaposoma kwa sauti.",
    "ta": "வணக்கம், என் பெயர் {name}. சத்தமாகப் படிக்கும்போது என் குரல் எப்படி ஒலிக்கிறது என்பதற்கான மாதிரி இது.",
    "te": "నమస్కారం, నా పేరు {name}. బిగ్గరగా చదివేటప్పుడు నా స్వరం ఎలా వినిపిస్తుందో తెలిపే నమూనా ఇది.",
    "th": "สวัสดี ฉันชื่อ {name} นี่คือตัวอย่างเสียงของฉันเวลาอ่านออกเสียง",
    "tr": "Merhaba, benim adım {name}. Bu, sesli okurken sesimin nasıl duyulduğuna dair bir örnektir.",
    "uk": "Привіт, мене звати {name}. Це зразок того, як звучить мій голос під час читання вголос.",
    "ur": "سلام، میرا نام {name} ہے۔ یہ ایک نمونہ ہے کہ بلند آواز میں پڑھتے وقت میری آواز کیسی سنائی دیتی ہے۔",
    "uz": "Salom, mening ismim {name}. Bu ovoz chiqarib o'qiganimda ovozim qanday eshitilishiga namuna.",
    "vi": "Xin chào, tên tôi là {name}. Đây là bản mẫu cho thấy giọng nói của tôi nghe như thế nào khi đọc thành tiếng.",
    "zh": "你好，我的名字是 {name}。这是我朗读时的声音示例。",
    "zu": "Sawubona, igama lami ngingu-{name}. Lesi yisibonelo sokuthi izwi lami lizwakala kanjani lapho ngifunda ngokuzwakalayo.",
}


def extract_display_name(short_name: str) -> str:
    tail = short_name.rsplit("-", 1)[-1]
    name = re.sub(r"(Multilingual)?Neural$", "", tail)
    # Insert space before internal capitals if present (e.g., XiaoxiaoDialects -> Xiaoxiao Dialects)
    name = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name)
    return name


def parse_locale_name(locale_name: str) -> tuple[str, str]:
    match = re.match(r"^(.+?)\s*\((.+)\)$", locale_name)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    return locale_name.strip(), ""


def build_phrase(locale: str, display_name: str) -> str:
    if locale in LOCALE_TEMPLATES:
        return LOCALE_TEMPLATES[locale].format(name=display_name)
    lang = locale.split("-")[0]
    template = LANG_TEMPLATES.get(lang, LANG_TEMPLATES["en"])
    return template.format(name=display_name)


async def synthesize_voice(
    sem: asyncio.Semaphore,
    voice: dict,
    index: int,
    total: int,
) -> dict:
    short_name = voice["ShortName"]
    locale = voice["Locale"]
    locale_name = voice.get("LocaleName") or locale
    language, region = parse_locale_name(locale_name)
    display_name = extract_display_name(short_name)
    text = build_phrase(locale, display_name)
    out_path = AUDIO_DIR / f"{short_name}.mp3"

    voice_tag = voice.get("VoiceTag") or {}
    personalities = voice_tag.get("VoicePersonalities") or []
    categories = voice_tag.get("ContentCategories") or []
    multilingual = "Multilingual" in short_name

    status = "ok"
    error_msg = ""

    if out_path.exists() and out_path.stat().st_size > 0:
        size_bytes = out_path.stat().st_size
    else:
        size_bytes = 0
        async with sem:
            for attempt in range(1, MAX_RETRIES + 1):
                try:
                    communicate = edge_tts.Communicate(text, short_name)
                    await communicate.save(str(out_path))
                    if out_path.exists() and out_path.stat().st_size > 0:
                        size_bytes = out_path.stat().st_size
                        status = "ok"
                        error_msg = ""
                        break
                    raise RuntimeError("Generated empty audio file")
                except Exception as exc:  # noqa: BLE001
                    status = "error"
                    error_msg = str(exc)
                    if out_path.exists() and out_path.stat().st_size == 0:
                        out_path.unlink(missing_ok=True)
                    if attempt < MAX_RETRIES:
                        await asyncio.sleep(1.2 * attempt)

    if (index + 1) % 25 == 0 or (index + 1) == total or status != "ok":
        marker = "OK" if status == "ok" else f"ERR ({error_msg})"
        print(f"[{index + 1}/{total}] {short_name}: {marker}", flush=True)

    return {
        "shortName": short_name,
        "displayName": display_name,
        "friendlyName": voice.get("FriendlyName", short_name),
        "gender": voice.get("Gender", "Unknown"),
        "locale": locale,
        "localeName": locale_name,
        "language": language,
        "languageCode": locale.split("-")[0],
        "region": region,
        "multilingual": multilingual,
        "personalities": personalities,
        "categories": categories,
        "text": text,
        "audio": f"audio/{short_name}.mp3",
        "sizeBytes": size_bytes,
        "status": status,
        "error": error_msg,
    }


async def main() -> int:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    voices = await edge_tts.list_voices()
    voices.sort(key=lambda v: (v["Locale"].lower(), v["ShortName"].lower()))
    total = len(voices)
    print(f"Found {total} voices. Generating samples into {AUDIO_DIR} ...", flush=True)

    sem = asyncio.Semaphore(CONCURRENCY)
    tasks = [
        synthesize_voice(sem, voice, idx, total)
        for idx, voice in enumerate(voices)
    ]
    records = await asyncio.gather(*tasks)

    VOICES_JSON.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    VOICES_JS.write_text(
        "window.VOICES_DATA = "
        + json.dumps(records, ensure_ascii=False)
        + ";\n",
        encoding="utf-8",
    )

    ok_count = sum(1 for r in records if r["status"] == "ok")
    err_count = total - ok_count
    print(f"Done: {ok_count}/{total} succeeded, {err_count} failed.", flush=True)
    return 0 if err_count == 0 else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
