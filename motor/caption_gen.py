from typing import Any, Dict, List


def generate_captions(
    baslik: str,
    alt_baslik: str,
    konu: str,
    config: Dict[str, Any],
) -> Dict[str, Any]:
    """Generate 3 ready-to-paste Turkish Instagram Reels caption styles + hashtags."""
    okul = config.get("okul_adi", "Okulumuz")
    insta = config.get("instagram", "")
    slogan = config.get("slogan", "")
    text = f"{baslik} {alt_baslik} {konu}".replace("İ", "i").replace("I", "ı").lower()

    # Topic-aware emoji & hashtags
    base_tags = ["#BahriAlpOrtaokulu", "#OkulEtkinlikleri", "#Eğitim", "#InstagramReels"]
    if any(k in text for k in ("robotik", "kodlama", "stem", "pergel", "bilişim", "teknoloji", "maker")):
        emoji = "🤖⚙️"
        topic_tags = ["#RobotikKodlama", "#STEM", "#MakerHareketi", "#BilişimTeknolojileri", "#GeleceğinMühendisleri"]
    elif any(k in text for k in ("fen", "deney", "bilim", "laboratuvar", "tübitak")):
        emoji = "🔬🧪"
        topic_tags = ["#FenBilimleri", "#BilimAtölyesi", "#Deney", "#TÜBİTAK", "#KeşfederekÖğren"]
    elif any(k in text for k in ("tören", "29 ekim", "10 kasım", "19 mayıs", "18 mart", "bayram", "atatürk")):
        emoji = "🇹🇷✨"
        topic_tags = ["#Gurur", "#Anma", "#Cumhuriyet", "#OkulTöreni", "#SaygıveÖzlemle"]
    elif any(k in text for k in ("kitap", "okuma", "kütüphane", "edebiyat", "türkçe", "şiir")):
        emoji = "📚✨"
        topic_tags = ["#KitapOkuma", "#Kütüphane", "#OkumaKültürü", "#Edebiyat"]
    elif any(k in text for k in ("ingilizce", "english", "dil", "speaking")):
        emoji = "🌍🗣️"
        topic_tags = ["#YabancıDil", "#İngilizce", "#SpeakingClub", "#DünyanınDiliniÖğren"]
    elif any(k in text for k in ("resim", "sanat", "sergi", "müzik", "koro", "tiyatro")):
        emoji = "🎨🎶"
        topic_tags = ["#SanatEğitimi", "#GörselSanatlar", "#Yaratıcılık", "#OkulSanat"]
    elif any(k in text for k in ("spor", "basketbol", "futbol", "turnuva", "gezi", "şenlik")):
        emoji = "🏆⚡"
        topic_tags = ["#OkulSporları", "#TakımRuhu", "#Gençlik", "#AktifYaşam"]
    else:
        emoji = "✨🎓"
        topic_tags = ["#ÖğrenciEtkinlikleri", "#DersİçiAnlar", "#BirlikteÖğreniyoruz"]

    all_tags = " ".join(base_tags + topic_tags)
    sub_line = f" ({alt_baslik})" if alt_baslik.strip() else ""
    footer = f"\n\n{slogan}" if slogan else ""
    follow = f"\n📲 {insta}" if insta else ""

    samimi = (
        f"{emoji} {baslik}{sub_line} anlarımızdan kareler!\n\n"
        f"{okul} öğrencilerimizle hem öğrendik hem de birlikte üretmenin heyecanını yaşadık. "
        f"Merak eden, araştıran ve üreten öğrencilerimizle gurur duyuyoruz! 👏💡"
        f"{footer}{follow}\n\n{all_tags}"
    )

    kurumsal = (
        f"{emoji} {okul} | {baslik}\n"
        f"{alt_baslik + chr(10) if alt_baslik.strip() else ''}\n"
        f"Öğrencilerimizin aktif katılımıyla gerçekleştirdiğimiz çalışmalarda iş birliği, "
        f"üretkenlik ve uygulamalı öğrenme bir aradaydı."
        f"{footer}{follow}\n\n{all_tags}"
    )

    kisa = (
        f"{emoji} {baslik}{sub_line} — {okul}"
        f"{' • ' + slogan if slogan else ''}\n\n{all_tags}"
    )

    return {
        "samimi": samimi,
        "kurumsal": kurumsal,
        "kisa": kisa,
        "hashtags": all_tags,
    }
