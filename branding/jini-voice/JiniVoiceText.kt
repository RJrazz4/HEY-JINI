package ai.antigem.jini.voice

/**
 * HEY JINI natural voice text (Hero, 17 Dec 2026 19:57): "Hindi bolte
 * rahata hai aur achanak se English word chale aata hai tab hichki jata
 * hai aur thoda natural tone tum dena, speed ka bhi dhyaan rakhna."
 *
 * Jad: voice model agla audio token predict karta hai. Beech me $ % @
 * jaise symbol, ya Hindi dhara me achanak English shabd aaye to model ka
 * confusion badhta hai — wahi hichki aur "sorry" wala human pattern hai.
 * Ilaaj model ko badalna nahi, use saaf text dena hai:
 * 1. Symbols shabdon me badlo ($500 -> 500 dollar, 50% -> 50 parsent).
 * 2. English shabd Hinglish dhwani me likho (update -> apdet,
 *    download -> daunlod) taaki ek hi dhara bane, bhasha na badle.
 * 3. Text zyada-tar Devanagari ho to English shabd bhi Devanagari
 *    dhwani me (अपडेट, डाउनलोड) — script bhi ek hi rahegi.
 * 4. Markdown, emoji, link, path, table — bolne layak nahi, saaf karo.
 * 5. Colon/semicolon/dash ko comma pause banao; aakhir me full stop,
 *    taaki awaaz latke nahi, natural girawat par ruke.
 *
 * Ye har engine (ElevenLabs, device, Google, OpenAI) se pehle chalta
 * hai — JarvisVoice.clean() ka ek hi darwaza hai.
 */
object JiniVoiceText {

    /** English shabd -> Hinglish dhwani (Roman). Sirf poora shabd badlega. */
    private val HINGLISH: Map<String, String> = mapOf(
        // roz ke shabd
        "please" to "pleez", "sorry" to "sori", "thank" to "thaink",
        "thanks" to "thainks", "welcome" to "welkam", "hello" to "helo",
        "hey" to "he", "hi" to "haai", "okay" to "oke", "ok" to "oke",
        "yes" to "yas", "good" to "gud", "great" to "gret",
        "best" to "best", "ready" to "redi", "easy" to "eezi",
        "simple" to "simpal", "hard" to "haard", "slow" to "slo",
        "fast" to "faast", "quick" to "kwik", "free" to "free",
        "full" to "ful", "empty" to "empti", "half" to "haaf",
        "double" to "dabal", "single" to "singal", "total" to "total",
        "new" to "nyoo", "old" to "old", "next" to "nekst",
        "last" to "laast", "first" to "farst", "second" to "sekand",
        "today" to "tude", "tomorrow" to "tumaaro", "night" to "naait",
        "morning" to "morning", "time" to "taaim", "minute" to "minit",
        "minutes" to "minit", "hour" to "aawar", "hours" to "aawar",
        "question" to "kweschan", "questions" to "kweschan",
        "answer" to "aansar", "answers" to "aansar",
        "problem" to "prablam", "problems" to "prablam",
        "issue" to "ishoo", "issues" to "ishoo",
        "work" to "wark", "working" to "warking", "job" to "job",
        "jobs" to "job", "task" to "taask", "tasks" to "taask",
        "project" to "projek", "projects" to "projek",
        "report" to "riport", "reports" to "riport",
        "result" to "rizalt", "results" to "rizalt",
        "name" to "nem", "word" to "ward", "words" to "ward",
        "sentence" to "sentens", "language" to "laingvej",
        "english" to "inglish", "natural" to "naichural",
        "tone" to "ton", "speed" to "speed", "voice" to "vois",
        "sound" to "saaund", "audio" to "odiyo", "music" to "myoozik",
        "song" to "song", "play" to "ple", "pause" to "poz",
        "volume" to "volyoom", "speaker" to "speekar",
        "microphone" to "maikrofon", "mic" to "maaik",
        "headphone" to "hedfon", "headphones" to "hedfon",
        // phone / app
        "phone" to "fon", "mobile" to "mobaail", "app" to "aip",
        "apps" to "aip", "application" to "aplikeshan",
        "screen" to "skreen", "button" to "batan", "click" to "klik",
        "settings" to "setings", "setting" to "seting",
        "account" to "akaunt", "accounts" to "akaunt",
        "login" to "login", "password" to "pasward",
        "notification" to "notifikeshan", "notifications" to "notifikeshan",
        "permission" to "parmishan", "permissions" to "parmishan",
        "battery" to "baitri", "charge" to "chaarj",
        "charging" to "chaarjing", "network" to "netwark",
        "data" to "deta", "internet" to "intarnet",
        "online" to "onlain", "offline" to "oflain",
        "browser" to "brauzar", "website" to "websaait",
        "page" to "pej", "home" to "hom", "back" to "baik",
        "front" to "frant", "left" to "left", "right" to "raait",
        "top" to "top", "bottom" to "botam", "side" to "saaid",
        "center" to "sentar", "middle" to "midal", "corner" to "kornar",
        "user" to "yoozar", "users" to "yoozar", "profile" to "profail",
        "group" to "groop", "channel" to "chainal",
        "channels" to "chainal", "subscriber" to "sabskraibar",
        "subscribers" to "sabskraibar", "view" to "vyoo",
        "views" to "vyooz", "like" to "laaik", "comment" to "koment",
        "comments" to "koment", "follow" to "folo",
        "follower" to "foloar", "followers" to "foloar",
        "share" to "sheyar", "search" to "sarch",
        "message" to "mesej", "messages" to "mesej",
        "call" to "kaal", "calling" to "kaaling",
        "photo" to "foto", "photos" to "foto", "camera" to "kaimra",
        "video" to "veediyo", "videos" to "veediyo",
        "image" to "imej", "icon" to "aikon", "logo" to "logo",
        "design" to "dizain", "look" to "luk", "style" to "staail",
        "color" to "kalar", "professional" to "profeshanal",
        "premium" to "preemiyam",
        // kaam / tech
        "update" to "apdet", "updates" to "apdet",
        "updating" to "apdeting", "download" to "daunlod",
        "downloads" to "daunlod", "downloading" to "daunloding",
        "upload" to "aplod", "uploads" to "aplod",
        "uploading" to "aploding", "install" to "instol",
        "installing" to "instoling", "uninstall" to "aninstol",
        "build" to "bild", "building" to "bilding",
        "error" to "erar", "errors" to "erar", "failed" to "feld",
        "fail" to "fel", "success" to "sakses",
        "complete" to "kampleet", "completed" to "kampleet",
        "start" to "staart", "stop" to "stop", "open" to "opan",
        "close" to "kloz", "save" to "sev", "delete" to "dileet",
        "check" to "chek", "checked" to "chekt",
        "checking" to "cheking", "fix" to "fiks", "fixed" to "fikst",
        "fixing" to "fiksing", "bug" to "bag", "bugs" to "bag",
        "crash" to "kraish", "hang" to "haing",
        "test" to "test", "testing" to "testing",
        "verify" to "verifaai", "verified" to "verifaid",
        "file" to "faail", "files" to "faail", "folder" to "foldar",
        "link" to "link", "links" to "link",
        "code" to "kod", "coding" to "koding",
        "developer" to "devalapar", "feature" to "feechur",
        "features" to "feechur", "future" to "fyoochar",
        "system" to "sistam", "automatic" to "otometik",
        "auto" to "oto", "switch" to "swich",
        "memory" to "memori", "model" to "modal", "models" to "modal",
        "token" to "tokan", "tokens" to "tokan",
        "quota" to "kwota", "limit" to "limit",
        "computer" to "kampyutar", "laptop" to "laiptop",
        "server" to "sarvar",
        "waiting" to "weting", "loading" to "loding",
        "processing" to "prosesing", "generating" to "jenareting",
        "speaking" to "speeking", "listening" to "lisning",
        "thinking" to "thinking", "reading" to "reeding",
        "writing" to "raaiting", "publish" to "pablish",
        "published" to "pablisht", "schedule" to "shejool",
        "live" to "laiv", "record" to "rikord",
        "recording" to "rikording",
        // paisa / number
        "money" to "mani", "payment" to "pement", "bank" to "baink",
        "price" to "praais", "plan" to "plaan",
        "number" to "nambar", "percent" to "parsent",
        "dollar" to "dolar", "dollars" to "dolar",
        "rupee" to "rupaya", "rupees" to "rupaye",
        "point" to "point", "plus" to "plas", "minus" to "maainas",
        // naam (dhwani me, taaki dhara na toote)
        "google" to "googal", "youtube" to "yootyoob",
        "facebook" to "fesbuk", "instagram" to "instagraam",
        "whatsapp" to "watsap", "github" to "githab",
        "elevenlabs" to "ilevan laibs", "eleven" to "ilevan",
        "labs" to "laibs", "email" to "imeel",
        "wifi" to "waai faai", "bluetooth" to "blootooth",
        "wireless" to "waayarles", "beta" to "beeta",
        "version" to "varshan", "you" to "yoo",
        "tube" to "tyoob", "whats" to "wats", "git" to "git",
        "hub" to "hab", "key" to "kee", "pass" to "paas",
    )

    /** Wahi shabd Devanagari dhwani me — text Devanagari ho tab. */
    private val DEVANAGARI: Map<String, String> = mapOf(
        "update" to "अपडेट", "updates" to "अपडेट",
        "download" to "डाउनलोड", "upload" to "अपलोड",
        "settings" to "सेटिंग्स", "setting" to "सेटिंग",
        "account" to "अकाउंट", "accounts" to "अकाउंट",
        "phone" to "फोन", "mobile" to "मोबाइल", "app" to "ऐप",
        "apps" to "ऐप", "voice" to "वॉइस", "message" to "मैसेज",
        "messages" to "मैसेज", "problem" to "प्रॉब्लम",
        "problems" to "प्रॉब्लम", "please" to "प्लीज़",
        "sorry" to "सॉरी", "thank" to "थैंक", "thanks" to "थैंक्स",
        "okay" to "ओके", "ok" to "ओके", "hello" to "हेलो",
        "video" to "वीडियो", "videos" to "वीडियो",
        "photo" to "फोटो", "camera" to "कैमरा",
        "internet" to "इंटरनेट", "online" to "ऑनलाइन",
        "offline" to "ऑफ़लाइन", "login" to "लॉगिन",
        "password" to "पासवर्ड", "screen" to "स्क्रीन",
        "button" to "बटन", "click" to "क्लिक",
        "notification" to "नोटिफिकेशन", "permission" to "परमिशन",
        "battery" to "बैटरी", "network" to "नेटवर्क",
        "data" to "डेटा", "browser" to "ब्राउज़र",
        "website" to "वेबसाइट", "page" to "पेज", "home" to "होम",
        "user" to "यूज़र", "profile" to "प्रोफ़ाइल",
        "group" to "ग्रुप", "channel" to "चैनल",
        "subscriber" to "सब्सक्राइबर", "views" to "व्यूज़",
        "view" to "व्यू", "comment" to "कमेंट", "share" to "शेयर",
        "search" to "सर्च", "call" to "कॉल", "image" to "इमेज",
        "icon" to "आइकन", "logo" to "लोगो", "design" to "डिज़ाइन",
        "build" to "बिल्ड", "error" to "एरर", "failed" to "फेल",
        "fail" to "फेल", "success" to "सक्सेस",
        "complete" to "कंप्लीट", "start" to "स्टार्ट",
        "stop" to "स्टॉप", "open" to "ओपन", "close" to "क्लोज़",
        "save" to "सेव", "delete" to "डिलीट", "check" to "चेक",
        "fix" to "फ़िक्स", "fixed" to "फ़िक्स", "bug" to "बग",
        "crash" to "क्रैश", "test" to "टेस्ट",
        "verify" to "वेरिफ़ाई", "verified" to "वेरिफ़ाइड",
        "file" to "फ़ाइल", "files" to "फ़ाइल", "folder" to "फ़ोल्डर",
        "link" to "लिंक", "code" to "कोड", "coding" to "कोडिंग",
        "developer" to "डेवलपर", "feature" to "फ़ीचर",
        "features" to "फ़ीचर", "system" to "सिस्टम",
        "automatic" to "ऑटोमैटिक", "auto" to "ऑटो",
        "switch" to "स्विच", "memory" to "मेमोरी",
        "model" to "मॉडल", "token" to "टोकन", "quota" to "कोटा",
        "limit" to "लिमिट", "computer" to "कंप्यूटर",
        "server" to "सर्वर", "install" to "इंस्टॉल",
        "uninstall" to "अनइंस्टॉल", "publish" to "पब्लिश",
        "schedule" to "शेड्यूल", "live" to "लाइव",
        "record" to "रिकॉर्ड", "audio" to "ऑडियो",
        "sound" to "साउंड", "music" to "म्यूज़िक",
        "volume" to "वॉल्यूम", "speaker" to "स्पीकर",
        "money" to "मनी", "payment" to "पेमेंट", "bank" to "बैंक",
        "price" to "प्राइस", "plan" to "प्लान", "free" to "फ्री",
        "number" to "नंबर", "percent" to "परसेंट",
        "dollar" to "डॉलर", "dollars" to "डॉलर",
        "point" to "पॉइंट", "plus" to "प्लस", "minus" to "माइनस",
        "google" to "गूगल", "youtube" to "यूट्यूब",
        "facebook" to "फ़ेसबुक", "instagram" to "इंस्टाग्राम",
        "whatsapp" to "व्हाट्सऐप", "github" to "गिटहब",
        "email" to "ईमेल", "wifi" to "वाई फ़ाई",
        "beta" to "बीटा", "version" to "वर्ज़न",
        "speed" to "स्पीड", "natural" to "नैचुरल", "tone" to "टोन",
        "english" to "इंग्लिश", "language" to "लैंग्वेज",
        "time" to "टाइम", "minute" to "मिनट", "minutes" to "मिनट",
        "hour" to "आवर", "ready" to "रेडी", "work" to "वर्क",
        "task" to "टास्क", "project" to "प्रोजेक्ट",
        "report" to "रिपोर्ट", "result" to "रिज़ल्ट",
        "name" to "नेम", "word" to "वर्ड",
    )

    /** Short form jo akshar-akshar bole jate hain. */
    private val ACRONYMS: Set<String> = setOf(
        "API", "APK", "TTS", "OTP", "UPI", "URL", "UI", "AI", "ID",
        "SMS", "GPS", "PDF", "CPU", "GPU", "RAM", "ROM", "USB", "SIM",
        "KYC", "EMI", "GST", "PAN", "IFSC", "HTML", "CSS", "JSON",
        "XML", "HTTP", "HTTPS", "SQL", "SDK", "CLI", "MCP", "LLM",
        "VO", "FB", "YT", "IG", "CEO", "PC", "TV", "AC", "DC",
    )

    private val LETTER_SOUND: Map<Char, String> = mapOf(
        'A' to "e", 'B' to "bee", 'C' to "see", 'D' to "dee",
        'E' to "ee", 'F' to "ef", 'G' to "jee", 'H' to "ech",
        'I' to "aai", 'J' to "je", 'K' to "ke", 'L' to "el",
        'M' to "em", 'N' to "en", 'O' to "o", 'P' to "pee",
        'Q' to "kyu", 'R' to "aar", 'S' to "es", 'T' to "tee",
        'U' to "yoo", 'V' to "vee", 'W' to "dabulyoo", 'X' to "eks",
        'Y' to "waai", 'Z' to "zed",
    )

    fun clean(raw: String): String {
        var t = raw
        // 1) Code, link, email — bolne layak roop
        t = t.replace(Regex("```[\\s\\S]*?```"), " code chhod diya ")
        t = t.replace(Regex("!\\[([^]]*)]\\([^)]*\\)"), "$1")
        t = t.replace(Regex("\\[([^]]+)]\\([^)]*\\)"), "$1")
        t = t.replace(Regex("https?://\\S+|www\\.\\S+"), " link ")
        t = t.replace(Regex("[\\w.+-]+@[\\w-]+\\.[\\w.]+"), " email ")
        t = t.replace("`", "")
        // 2) Line wale nishan: heading, bullet, table
        t = t.replace(Regex("(?m)^\\s*#{1,6}\\s+"), "")
        t = t.replace(Regex("(?m)^\\s*>\\s?"), "")
        t = t.replace(Regex("(?m)^\\s*[-*•]\\s+"), "")
        t = t.replace(Regex("(?m)^\\s*\\d+[.)]\\s+"), "")
        t = t.replace(Regex("(?m)^[|:\\-\\s]+$"), " ")
        t = t.replace("|", ", ")
        // 3) Emoji aur tasveer wale nishan hatao (awaaz atki hai inse)
        t = t.replace(Regex("[\\u2600-\\u27BF\\uFE0F\\u200D]"), " ")
        t = t.replace(Regex("[\\uD83C-\\uD83E][\\uDC00-\\uDFFF]"), " ")
        // 4) Paisa aur percent — symbol nahi, shabd
        t = t.replace(Regex("₹\\s?(\\d[\\d,]*(?:\\.\\d+)?)"), "$1 rupaye")
        t = t.replace(Regex("\\$\\s?(\\d[\\d,]*(?:\\.\\d+)?)"), "$1 dollar")
        t = t.replace(Regex("(\\d[\\d,]*(?:\\.\\d+)?)\\s?%"), "$1 percent")
        t = t.replace("%", " percent ")
        t = t.replace("$", " dollar ")
        t = t.replace("₹", " rupaye ")
        // 5) Number saaf: 1,000 -> 1000, 1.5 -> 1 point 5, 19:00 -> 19 baje
        t = t.replace(Regex("(\\d),(\\d)"), "$1$2")
        t = t.replace(Regex("(\\d),(\\d)"), "$1$2")
        t = t.replace(Regex("\\b(\\d{1,2}):00\\b"), "$1 baje")
        t = t.replace(Regex("\\b(\\d{1,2}):(\\d{2})\\b"), "$1 bajkar $2 minute")
        repeat(3) { t = t.replace(Regex("(\\d)\\.(\\d)"), "$1 point $2") }
        t = t.replace(Regex("([A-Za-z])\\.(\\d)"), "$1 point $2")
        // 6) Baaki symbol shabdon / pause me
        t = t.replace("&", " aur ")
        t = t.replace(Regex("(\\d)\\s*\\+\\s*(\\d)"), "$1 plus $2")
        t = t.replace("+", " ")
        t = t.replace("=", " barabar ")
        t = t.replace("<", " se kam ")
        t = t.replace(">", " se zyada ")
        t = t.replace("~", " lagbhag ")
        t = t.replace(Regex("#(\\w+)"), "$1")
        t = t.replace("#", " ")
        t = t.replace("@", " at ")
        t = t.replace("^", " ")
        t = t.replace("\\", ", ")
        t = t.replace("/", ", ")
        t = t.replace("_", " ")
        t = t.replace(Regex("[()\\[\\]{}]"), ", ")
        t = t.replace(Regex("[\"'‘’“”]"), "")
        t = t.replace(Regex("[*_]+"), "")
        // 7) Pause wale nishan: colon/semicolon/dash -> comma, ... -> full stop
        t = t.replace(Regex("\\.{3,}"), ". ")
        t = t.replace(Regex("[;:—–]"), ", ")
        t = t.replace(Regex("\\s-\\s"), ", ")
        t = t.replace("-", " ")
        // 8) camelCase tod do (finalVideo -> final Video)
        t = t.replace(Regex("([a-z])([A-Z])"), "$1 $2")
        t = t.replace(Regex("([A-Z]+)([A-Z][a-z])"), "$1 $2")
        // 9) English shabd Hinglish/Devanagari dhwani me; short form akshar se
        val devanagari = t.count { it in 'ऀ'..'ॿ' }
        val latin = t.count { it in 'a'..'z' || it in 'A'..'Z' }
        val useDeva = devanagari > 0 && devanagari >= latin / 2
        t = Regex("[A-Za-z]+").replace(t) { m ->
            val word = m.value
            val lower = word.lowercase()
            when {
                word in ACRONYMS ->
                    word.map { LETTER_SOUND[it] ?: it.lowercase() }
                        .joinToString(" ")
                useDeva && DEVANAGARI.containsKey(lower) -> DEVANAGARI.getValue(lower)
                HINGLISH.containsKey(lower) -> HINGLISH.getValue(lower)
                // Bina swar wala chhota ALL-CAPS = short form (XYZ type)
                word.length in 2..5 && word == word.uppercase() &&
                    word.none { it in "AEIOU" } ->
                    word.map { LETTER_SOUND[it] ?: it.lowercase() }
                        .joinToString(" ")
                word.length > 2 && word == word.uppercase() -> lower
                else -> word
            }
        }
        // 10) Viram saaf: dohra nishan, khaali comma, aakhir me full stop
        t = t.replace(Regex("\\s+"), " ")
        t = t.replace(Regex("\\s+([,.!?।])"), "$1")
        t = t.replace(Regex("([,.!?।])\\1+"), "$1")
        t = t.replace(Regex(",\\s*([.!?।])"), "$1")
        t = t.replace(Regex("^[,\\s]+"), "").trim()
        if (t.isNotEmpty() && t.last() !in ".!?।") t += "."
        return t
    }
}
