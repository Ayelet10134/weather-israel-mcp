# Weather Israel MCP

סוכן צ'אט בטרמינל שעונה על שאלות על מזג האוויר בישראל.
הסוכן פותח דפדפן, מחפש את העיר באתר [Weather2day](https://www.weather2day.co.il/forecast), קורא את התחזית ועונה בשפה חופשית.

## מטרת הפרויקט

- לממש MCP Server שחושף Tools למודל שפה (LLM).
- לשלוט בדפדפן באמצעות Playwright, בלי API מובנה של מזג אוויר.
- לספק למודל מידע עדכני מהדף, כדי שיענה לפיו ולא ינחש (RAG).

## איך זה עובד

```
host.py ──┬── client.py ── weather_USA.py     (API)
          └── client.py ── weather_Israel.py  (Playwright)
```

| קובץ | תפקיד |
|---|---|
| `host.py` | הצ'אט בטרמינל. שולח ל-LLM את השאלה ואת רשימת ה-Tools, ומפעיל את ה-Tools שהוא מבקש |
| `host_gemini.py` | אותו צ'אט עם Gemini במקום Claude. יורש מ-`host.py` ומחליף רק את הפנייה למודל |
| `client.py` | MCP Client גנרי שמחבר בין ה-Host לשרת |
| `weather_USA.py` | MCP Server לתחזית בארה"ב |
| `weather_Israel.py` | MCP Server לתחזית בישראל |

## ה-Tools של `weather_Israel.py`

ה-LLM מפעיל אותם לפי הסדר:

1. `open_weather_forecast_israel` – פותח את הדפדפן ומנווט לאתר.
2. `enter_weather_forecast_city_israel` – מקליד את שם העיר בשדה החיפוש.
3. `select_weather_forecast_city_israel` – בוחר את העיר מהרשימה. אם יש פריט ששמו זהה לעיר הוא נבחר, ואחרת נבחר הפריט הראשון.
4. `get_weather_forecast_content_israel` – קורא את הטקסט מהדף, מנקה אותו ומחזיר אותו ל-LLM.

## התקנה והרצה

דרוש [uv](https://docs.astral.sh/uv/) ומפתח API של Anthropic או של Gemini.

1. התקנת הספריות:

   ```bash
   uv sync
   ```

2. התקנת הדפדפן עבור Playwright:

   ```bash
   uv run playwright install chromium
   ```

3. יצירת קובץ `.env` לפי הדוגמה שב-`.env.example`:

   ```
   ANTHROPIC_API_KEY=your_anthropic_api_key
   GEMINI_API_KEY=your_gemini_api_key
   ```

   מספיק המפתח של המודל שמריצים.

4. הפעלת הצ'אט:

   ```bash
   uv run host.py          # Claude
   uv run host_gemini.py   # Gemini
   ```

ליציאה מהצ'אט מקלידים `quit`.

### שגיאת תעודה (`UnknownIssuer`) ברשת עם סינון

ב-PowerShell, לפני שלבים 1 ו-2:

```powershell
$env:UV_SYSTEM_CERTS = "true"
$env:UV_NATIVE_TLS = "true"
$env:NODE_OPTIONS = "--use-system-ca"
```

## דוגמאות לשאלות

- מה מזג האוויר עכשיו בחיפה?
- האם צפוי גשם הערב בירושלים?
- מה תהיה הטמפרטורה בחיפה בשעה 20:00?
- איפה קר יותר עכשיו, בירושלים או בחיפה?
- What is the forecast in California?

### דוגמת הרצה (Gemini)

```
Query: מה התחזית מזג אויר בחיפה?

[Calling tool weather_Israel__open_weather_forecast_israel with args {}]
[Calling tool weather_Israel__enter_weather_forecast_city_israel with args {'city': 'חיפה'}]
[Calling tool weather_Israel__select_weather_forecast_city_israel with args {}]
[Calling tool weather_Israel__get_weather_forecast_content_israel with args {}]
להלן תחזית מזג האוויר המעודכנת לחיפה:
טמפרטורה: 12.7°C
לחות: 92%
רוח: דרום-מערבית במהירות של כ-15.5 קמ"ש (משבים עד 24 קמ"ש)
...
```

## מגבלות

- התחזית השעתית בישראל היא להיום בלבד.
- הקוד תלוי במבנה האתר, ושינוי בו עלול לדרוש עדכון של ה-locators.