import os, re, io, base64, hashlib
from urllib.parse import urlparse, urljoin
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl
from playwright.async_api import async_playwright
from PIL import Image, ImageDraw, ImageFont
import requests

app = FastAPI(title="Manhwa Reader FR")
app.mount("/static", StaticFiles(directory="static"), name="static")

OCR_READER = None
MAX_IMAGES = int(os.getenv("MAX_IMAGES", "40"))
LIBRE_URL = os.getenv("LIBRETRANSLATE_URL", "https://libretranslate.com")
LIBRE_KEY = os.getenv("LIBRETRANSLATE_API_KEY", "")

class ChapterRequest(BaseModel):
    url: HttpUrl
    source_language: str = "en"

def get_reader():
    global OCR_READER
    if OCR_READER is None:
        import easyocr
        OCR_READER = easyocr.Reader(["en", "ko", "ja", "ch_sim"], gpu=False)
    return OCR_READER

def translate(text, source):
    payload = {"q": text, "source": source, "target": "fr", "format": "text"}
    if LIBRE_KEY:
        payload["api_key"] = LIBRE_KEY
    try:
        r = requests.post(LIBRE_URL.rstrip("/") + "/translate", data=payload, timeout=30)
        r.raise_for_status()
        return r.json().get("translatedText") or text
    except Exception:
        return text

def image_to_data(img):
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

async def collect_images(url):
    parsed = urlparse(str(url))
    if parsed.scheme not in ("http", "https"):
        raise HTTPException(400, "Adresse web non prise en charge.")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 1280, "height": 900})
        try:
            await page.goto(str(url), wait_until="domcontentloaded", timeout=45000)
            await page.wait_for_timeout(3500)
            # Défilement progressif pour déclencher le chargement différé des pages.
            for _ in range(8):
                await page.evaluate("window.scrollBy(0, Math.max(700, window.innerHeight))")
                await page.wait_for_timeout(500)
            image_urls = await page.locator("img").evaluate_all("""els => els.map(i =>
              i.currentSrc || i.src || i.getAttribute('data-src') || i.getAttribute('data-lazy-src')
            ).filter(Boolean)""")
            # Les images minuscules (avatars, logos) sont écartées via dimensions navigateur.
            candidates = await page.locator("img").evaluate_all("""els => els.map(i => ({
              src: i.currentSrc || i.src || i.getAttribute('data-src') || i.getAttribute('data-lazy-src'),
              w: i.naturalWidth || i.width, h: i.naturalHeight || i.height
            })).filter(x => x.src && x.w > 300 && x.h > 250)""")
            seen, result = set(), []
            for item in candidates:
                src = urljoin(str(url), item["src"])
                if src not in seen:
                    seen.add(src); result.append(src)
                if len(result) >= MAX_IMAGES: break
            return result
        finally:
            await browser.close()

def render_page(image_bytes, source):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    reader = get_reader()
    # EasyOCR renvoie polygone, texte, confiance.
    results = reader.readtext(image_bytes, detail=1, paragraph=False)
    draw = ImageDraw.Draw(img)
    try:
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        font = ImageFont.truetype(font_path, 22)
    except Exception:
        font = ImageFont.load_default()
    for box, original, confidence in results:
        if confidence < 0.25 or not original.strip():
            continue
        translated = translate(original, source)
        if translated.strip() == original.strip():
            continue
        xs = [p[0] for p in box]; ys = [p[1] for p in box]
        x1, y1, x2, y2 = max(0,int(min(xs)-5)), max(0,int(min(ys)-5)), min(img.width,int(max(xs)+5)), min(img.height,int(max(ys)+5))
        # Masquage simplifié : fonctionne mieux dans les bulles claires.
        draw.rectangle((x1,y1,x2,y2), fill=(255,255,255))
        max_width = max(30, x2-x1-8)
        words, lines, line = translated.split(), [], ""
        for word in words:
            trial = (line + " " + word).strip()
            if draw.textbbox((0,0), trial, font=font)[2] <= max_width:
                line = trial
            else:
                if line: lines.append(line)
                line = word
        if line: lines.append(line)
        line_h = max(16, draw.textbbox((0,0), "Ag", font=font)[3] + 2)
        y = y1 + 2
        for ln in lines[:max(1, (y2-y1)//line_h)]:
            draw.text((x1+4,y), ln, fill=(20,20,20), font=font)
            y += line_h
    return image_to_data(img)

@app.get("/", response_class=HTMLResponse)
def home():
    return open("static/index.html", encoding="utf-8").read()

@app.post("/api/translate")
async def translate_chapter(req: ChapterRequest):
    try:
        urls = await collect_images(str(req.url))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"Impossible de lire ce chapitre : {str(e)[:250]}")
    if not urls:
        raise HTTPException(422, "Aucune page détectée. Le site peut utiliser un lecteur non compatible ou bloquer l'accès.")
    pages = []
    for idx, img_url in enumerate(urls):
        try:
            resp = requests.get(img_url, timeout=25, headers={"User-Agent":"Mozilla/5.0"})
            resp.raise_for_status()
            translated = render_page(resp.content, req.source_language)
            pages.append({"number": idx+1, "image": translated})
        except Exception:
            # Afficher l'originale si OCR/traduction échoue.
            try:
                raw = requests.get(img_url, timeout=20, headers={"User-Agent":"Mozilla/5.0"}).content
                original = Image.open(io.BytesIO(raw)).convert("RGB")
                pages.append({"number": idx+1, "image": image_to_data(original), "warning":"Traduction indisponible pour cette page"})
            except Exception:
                continue
    return JSONResponse({"title":"Chapitre importé", "pages":pages, "count":len(pages)})

@app.get("/health")
def health():
    return {"ok": True}
