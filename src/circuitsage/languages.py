import re

TEXT={
"Roman Urdu":[
"Kaam rok dein aur door rahein. Mahir technician se rabta karein. Fori khatre mein emergency service ko call karein.",
"Kya freezer abhi bhi thanda hai?",
"Kya screen par monitor ka menu ya no-signal paigham nazar aaya tha?",
"Kya computer ne board ko USB par pehle pehchana tha?",
"Kya koi error code ya warning nazar aayi thi?",
"Cooling aur hawa ki gardish ka masla mumkin hai. Darwaze ki bandish aur display ki setting ka zikr technician se karein.",
"Video signal ya display ka masla mumkin hai. Technician ko light, menu aur input ki halat batayein.",
"USB connection ya startup ka masla mumkin hai. Purana boot log aur board revision technician ko dikhayein.",
"Wajah ki tasdeeq nahi hui. Technician ko alamat aur error code batayein. Repair se pehle likhi hui qeemat lein.",
"Service se pehle warranty aur parts ki qeemat maloom karein."],
"اردو":[
"کام روک دیں اور دور رہیں۔ ماہر ٹیکنیشن سے رابطہ کریں۔ فوری خطرے میں ایمرجنسی سروس کو کال کریں۔",
"کیا فریزر اب بھی ٹھنڈا ہے؟",
"کیا سکرین پر مانیٹر کا مینو یا سگنل کا پیغام نظر آیا تھا؟",
"کیا کمپیوٹر نے پہلے اس بورڈ کو یو ایس بی پر پہچانا تھا؟",
"کیا کوئی خرابی کا کوڈ یا انتباہ نظر آیا تھا؟",
"ٹھنڈک یا ہوا کی گردش میں مسئلہ ہو سکتا ہے۔ دروازے اور درجہ حرارت کی ترتیب کا ذکر ٹیکنیشن سے کریں۔",
"سگنل یا ڈسپلے کا مسئلہ ممکن ہے۔ ٹیکنیشن کو لائٹ، مینو اور ان پٹ کی حالت بتائیں۔",
"یو ایس بی رابطے یا آغاز کا مسئلہ ممکن ہے۔ پہلے سے موجود لاگ اور بورڈ کی تفصیل ٹیکنیشن کو دکھائیں۔",
"وجہ کی تصدیق نہیں ہوئی۔ ٹیکنیشن کو علامات اور خرابی کا کوڈ بتائیں۔ مرمت سے پہلے تحریری قیمت لیں۔",
"سروس سے پہلے وارنٹی اور پرزوں کی قیمت معلوم کریں۔"]}


def localized(language,context,done):
    i=next((n for n,pat in enumerate(["refrigerator|fridge|frij|فریج","monitor|screen|display|مانیٹر","esp32|board|بورڈ"],1) if re.search(pat,context,re.I)),4)
    return TEXT[language][i+(4 if done else 0)]
