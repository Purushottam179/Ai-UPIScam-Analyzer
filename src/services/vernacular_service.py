"""
Vernacular Multilingual Localization and Audio Alert Service.

Provides verified translations and Web Speech audio alert generators in 6 Indian languages:
English, Hindi, Tamil, Telugu, Bengali, and Marathi.
"""

from typing import Dict, Any, List


class VernacularWarningService:
    """Delivers multilingual safety warnings and browser speech synthesis alerts."""

    LANGUAGES = {
        "en": "English",
        "hi": "हिन्दी (Hindi)",
        "ta": "தமிழ் (Tamil)",
        "te": "తెలుగు (Telugu)",
        "bn": "বাংলা (Bengali)",
        "mr": "मराठी (Marathi)"
    }

    TRANSLATIONS = {
        "en": {
            "golden_rule_title": "THE GOLDEN RULE OF UPI SECURITY",
            "golden_rule_body": "You NEVER need to enter your UPI PIN or OTP to receive money, claim cashbacks, or accept refunds.",
            "critical_warning": "CRITICAL RISK: Suspected Fraudulent Transfer!",
            "critical_advisory": "Do NOT enter your UPI PIN. Entering your PIN will DEDUCT money from your bank account immediately.",
            "speech_text": "Warning! You never need to enter your UPI PIN to receive money. Do not proceed with this payment."
        },
        "hi": {
            "golden_rule_title": "UPI सुरक्षा का स्वर्ण नियम",
            "golden_rule_body": "पैसे प्राप्त करने, कैशबैक लेने या रिफंड पाने के लिए आपको कभी भी अपना UPI पिन या OTP दर्ज करने की आवश्यकता नहीं होती है।",
            "critical_warning": "गंभीर खतरा: संदिग्ध धोखाधड़ी लेन-देन!",
            "critical_advisory": "अपना UPI पिन दर्ज न करें! पिन दर्ज करने पर आपके बैंक खाते से तुरंत पैसे कट जाएंगे।",
            "speech_text": "सावधान! पैसे प्राप्त करने के लिए कभी भी अपना UPI पिन दर्ज न करें। यह धोखाधड़ी हो सकती है।"
        },
        "ta": {
            "golden_rule_title": "UPI பாதுகாப்பின் தங்க விதி",
            "golden_rule_body": "பணம் பெறவோ, கேஷ்பேக் பெறவோ அல்லது ரீஃபண்ட் பெறவோ உங்கள் UPI பின்னை உள்ளிட தேவையில்லை.",
            "critical_warning": "ஆபத்து எச்சரிக்கை: சந்தேகத்திற்கிடமான மோசடி பரிவர்த்தனை!",
            "critical_advisory": "உங்கள் UPI பின்னை உள்ளிட வேண்டாம். பின் உள்ளிடுவது உங்கள் கணக்கிலிருந்து பணத்தை கழித்துவிடும்.",
            "speech_text": "எச்சரிக்கை! பணம் பெற உங்கள் UPI பின்னை ஒருபோதும் உள்ளிட வேண்டாம்."
        },
        "te": {
            "golden_rule_title": "UPI భద్రత యొక్క సువర్ణ నియమం",
            "golden_rule_body": "డబ్బు స్వీకరించడానికి లేదా క్యాష్‌బ్యాక్ పొందడానికి మీరు ఎప్పుడూ మీ UPI పిన్ లేదా OTP ని నమోదు చేయాల్సిన అవసరం లేదు.",
            "critical_warning": "ప్రమాద హెచ్చరిక: అనుమానాస్పద మోసపూరిత లావాదేవీ!",
            "critical_advisory": "మీ UPI పిన్‌ను నమోదు చేయవద్దు! పిన్ నమోదు చేయడం వల్ల మీ ఖాతా నుండి వెంటనే డబ్బు కట్ అవుతుంది.",
            "speech_text": "హెచ్చరిక! డబ్బు అందుకోవడానికి మీ UPI పిన్‌ను ఎప్పుడూ నమోదు చేయవద్దు."
        },
        "bn": {
            "golden_rule_title": "ইউপিআই সুরক্ষার সুবর্ণ নিয়ম",
            "golden_rule_body": "টাকা পেতে, ক্যাশব্যাক দাবি করতে বা রিফান্ড পেতে আপনাকে কখনই আপনার ইউপিআই পিন দিতে হবে না।",
            "critical_warning": "গুরুত্বপূর্ণ সতর্কতা: সন্দেহজনক প্রতারণামূলক লেনদেন!",
            "critical_advisory": "আপনার ইউপিআই পিন প্রবেশ করাবেন না। পিন দিলে আপনার অ্যাকাউন্ট থেকে টাকা কেটে নেওয়া হবে।",
            "speech_text": "সাবধান! টাকা পাওয়ার জন্য কখনই আপনার ইউপিআই পিন প্রবেশ করাবেন না।"
        },
        "mr": {
            "golden_rule_title": "UPI सुरक्षेचा सुवर्ण नियम",
            "golden_rule_body": "पैसे मिळवण्यासाठी, कॅशबॅकसाठी किंवा परतावा मिळवण्यासाठी तुम्हाला तुमचा UPI पिन किंवा OTP टाकण्याची अजिबात गरज नसते.",
            "critical_warning": "धोकादायक इशारा: संशयास्पद फसवणूक व्यवहार!",
            "critical_advisory": "तुमचा UPI पिन टाकू नका! पिन टाकल्यास तुमच्या बँक खात्यातून त्वरित पैसे कापले जातील.",
            "speech_text": "सावधान! पैसे मिळवण्यासाठी कधीही तुमचा UPI पिन टाकू नका."
        }
    }

    @classmethod
    def get_supported_languages(cls) -> Dict[str, str]:
        """Return dict of language codes to display names."""
        return dict(cls.LANGUAGES)

    @classmethod
    def get_warning_content(cls, lang_code: str = "en") -> Dict[str, str]:
        """Retrieve verified safety messages in target language."""
        code = lang_code.lower() if lang_code.lower() in cls.TRANSLATIONS else "en"
        return dict(cls.TRANSLATIONS[code])

    @classmethod
    def generate_speech_button_html(cls, lang_code: str = "en") -> str:
        """
        Generate self-contained HTML5 Web Speech audio player button.
        Runs entirely in the user's browser with no network latency.
        """
        content = cls.get_warning_content(lang_code)
        speech_text = content["speech_text"].replace("'", "\\'")
        lang_locale = {
            "en": "en-IN",
            "hi": "hi-IN",
            "ta": "ta-IN",
            "te": "te-IN",
            "bn": "bn-IN",
            "mr": "mr-IN"
        }.get(lang_code, "en-IN")

        html_code = f"""
        <div style="margin: 0.5rem 0;">
            <button onclick="
                if ('speechSynthesis' in window) {{
                    window.speechSynthesis.cancel();
                    var msg = new SpeechSynthesisUtterance('{speech_text}');
                    msg.lang = '{lang_locale}';
                    msg.rate = 0.95;
                    msg.pitch = 1.0;
                    window.speechSynthesis.speak(msg);
                }} else {{
                    alert('Browser speech synthesis is not supported in this browser.');
                }}
            " style="background-color: #ef4444; color: white; border: none; border-radius: 6px; padding: 0.45rem 0.9rem; font-weight: 700; font-size: 0.82rem; cursor: pointer; display: inline-flex; align-items: center; gap: 0.4rem; box-shadow: 0 2px 4px rgba(0,0,0,0.3);">
                <span>🔊</span> Listen Spoken Warning ({cls.LANGUAGES.get(lang_code, 'Audio')})
            </button>
        </div>
        """
        return html_code
