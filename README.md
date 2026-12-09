# سند (sanad-rag)

تطبيق صغير يجيب عن أسئلة **عربية** من ملفات محلية ويذكر **اسم الملف** كمصدر. يعمل على جهازك بـ Python فقط — بدون Docker وبدون مفتاح API سحابي.

الفكرة مستوحاة من نمط المشروع التعليمي [mini-rag](https://github.com/bakrianoo/mini-rag)؛ هذه النسخة مختصرة ومحلية للتجربة والتعديل.

## المتطلبات

- Python **3.11** أو أحدث
- اتصال إنترنت **عند أول فهرسة** لتنزيل نموذج التضمين (مرة واحدة). إذا تعذر التنزيل، يعمل البحث بمطابقة الكلمات العربية.

## التثبيت والتشغيل

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
pip install -e .

python -m sanad_rag index
python -m sanad_rag ask "كم يوم إجازة سنوية؟"
python -m sanad_rag eval
```

- **index**: يقرأ `data/docs` (ملفات `.txt` و`.md`)، يقطّع النص، ويحفظ الفهرس في `data/index.sqlite3`.
- **ask**: يطبع مقتطفاً من أقرب مقطع مع اسم الملف.
- **eval**: يشغّل الأسئلة في `eval/questions.json` ويطبع نسبة الإجابات التي رجعت الملف المتوقع.

## الاختبارات

```bash
python -m unittest discover -s tests -v
```

## هيكل المشروع

| المسار | الوصف |
|--------|--------|
| `src/sanad_rag/` | الحزمة القابلة للتشغيل (`index`, `ask`, `eval`) |
| `data/docs/` | مستندات عربية تجريبية (سياسات شركة) |
| `eval/questions.json` | أسئلة تقييم مع الملف المتوقع |
| `data/index.sqlite3` | يُنشأ محلياً ولا يُرفع إلى Git |

## لاحقاً (خارج هذه النسخة)

واجهة REST، Ollama لتوليد إجابات صياغة، Docker، Postgres — بعد استقرار الاسترجاع المحلي.