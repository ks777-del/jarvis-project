from langdetect import detect
from deep_translator import GoogleTranslator

def translate_to_english(text):
    lang = detect(text)
    if lang != "en":
        return GoogleTranslator(source='auto', target='en').translate(text), lang
    return text, "en"

def translate_back(text, lang):
    if lang != "en":
        return GoogleTranslator(source='en', target=lang).translate(text)
    return text