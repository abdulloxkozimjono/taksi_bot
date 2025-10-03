# bot/main.py
import asyncio
import logging
import os
from typing import Dict, Optional
import httpx
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
    Message, CallbackQuery
)

# ========== CONFIG ==========
# NOTE: you can keep these hardcoded for local testing, but it's safer to use env vars
BOT_TOKEN = os.environ.get("BOT_TOKEN", "7507781944:AAHjnNCdOsiN26zWPJIPQsYD-dVMfz4QZ7E")
API_BASE_URL = os.environ.get("API_BASE_URL", "http://127.0.0.1:8000")
BOT_API_KEY = os.environ.get("BOT_API_KEY", "taksibot")  # this header key is expected by the server (X-BOT-KEY)
GOOGLE_MAPS_API_KEY = os.environ.get("GOOGLE_MAPS_API_KEY", "pk.eyJ1IjoiaWJyb2hpbTk4IiwiYSI6ImNtZzk0YnUwMjBjMGIybnIwMmh6bWJkcDMifQ.tuBxw_nyXH4-fZZ-L2vlNQ")

TAXI_RATE_PER_KM = 4500
CARGO_RATE_PER_KG = 4500
DRIVER_TIMEOUT = 30  # seconds

# Endpoints (must match your DRF urls)
ORDERS_ENDPOINT = f"{API_BASE_URL}/api/order/create/"
PROMO_ENDPOINT = f"{API_BASE_URL}/api/promo/check/"
RATING_ENDPOINT = f"{API_BASE_URL}/api/rating/create/"
COMPLAINT_ENDPOINT = f"{API_BASE_URL}/api/complaint/create/"
PAYMENT_ENDPOINT = f"{API_BASE_URL}/api/payment/create/"
PROFILE_ENDPOINT = f"{API_BASE_URL}/api/driver/profile/"

REGIONS = ["Andijon", "Farg‘ona", "Namangan", "Toshkent",
           "Samarqand", "Buxoro", "Xorazm", "Navoiy",
           "Qashqadaryo", "Surxondaryo", "Jizzax", "Sirdaryo"]

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# ========== KEYBOARDS ==========
main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🚖 Taxi buyurtma berish")],
        [KeyboardButton(text="📦 Cargo buyurtma berish")],
        [KeyboardButton(text="📢 Shikoyat yuborish")],
        [KeyboardButton(text="⭐ Haydovchini baholash")],
        [KeyboardButton(text="👤 Mening profilim")]
    ],
    resize_keyboard=True
)


def regions_inline(order_type: str) -> InlineKeyboardMarkup:
    buttons = [[InlineKeyboardButton(text=r, callback_data=f"select:{order_type}:{r}")] for r in REGIONS]
    buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data=f"select:{order_type}:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

confirm_kb = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="confirm:yes")],
    [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="confirm:no")]
])

ask_address_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📍 Joylashuvni yuborish", request_location=True)],
        [KeyboardButton(text="📝 Manzilni yozish")],
        [KeyboardButton(text="❌ Bekor qilish")]
    ],
    resize_keyboard=True
)

# ========== FSM STATES ==========
class OrderStates(StatesGroup):
    waiting_region = State()
    waiting_address_or_location = State()
    waiting_location = State()
    waiting_address_text = State()
    waiting_confirm = State()
    waiting_cargo_type = State()
    waiting_cargo_weight = State()
    waiting_destination_location = State()

class ComplaintStates(StatesGroup):
    waiting_text = State()

class RatingStates(StatesGroup):
    waiting_score = State()
    waiting_comment = State()

# ========== HELPERS ==========
async def post_to_api(url: str, json_data: dict) -> httpx.Response:
    headers = {"X-BOT-KEY": BOT_API_KEY}
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(url, json=json_data, headers=headers)
        return r

async def get_distance_km(origin: Dict[str, float], destination: Dict[str, float]) -> float:
    # keep original logic but make it robust: if Google API fails -> return default 1 km
    try:
        url = f"https://maps.googleapis.com/maps/api/distancematrix/json?origins={origin['lat']},{origin['lon']}&destinations={destination['lat']},{destination['lon']}&key={GOOGLE_MAPS_API_KEY}"
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url)
        data = r.json()
        if data.get("status") == "OK":
            elem = data["rows"][0]["elements"][0]
            if elem.get("status") == "OK":
                return elem["distance"]["value"] / 1000
    except Exception:
        pass
    return 1.0

# ========== START HANDLER ==========
@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Salom! TaxiBot ishga tushdi 🚖\nQuyidagidan tanlang:", reply_markup=main_menu)

# ========== MAIN MENU HANDLERS ==========
# use contains to be resilient to extra whitespace or emoji differences
@dp.message(F.text.contains("Taxi buyurtma"))
async def taxi_start(message: Message, state: FSMContext):
    await state.set_state(OrderStates.waiting_region)
    await state.update_data(order_type="taxi", user_id=message.from_user.id)
    await message.answer("🚖 Iltimos, viloyatingizni tanlang:", reply_markup=regions_inline("taxi"))

@dp.message(F.text.contains("Cargo buyurtma"))
async def cargo_start(message: Message, state: FSMContext):
    await state.set_state(OrderStates.waiting_region)
    await state.update_data(order_type="cargo", user_id=message.from_user.id)
    await message.answer("📦 Iltimos, viloyatingizni tanlang:", reply_markup=regions_inline("cargo"))

# ========== REGION CALLBACK ==========
@dp.callback_query(F.data.startswith("select:"))
async def region_selected(call: CallbackQuery, state: FSMContext):
    await call.answer()
    try:
        _, order_type, region = call.data.split(":", 2)
    except ValueError:
        await call.message.edit_text("Xatolik! /start ni bosing.")
        return
    if region == "cancel":
        await state.clear()
        await call.message.edit_text("❌ Buyurtma bekor qilindi.")
        await call.message.answer("⬅️ Asosiy menyu", reply_markup=main_menu)
        return
    await state.update_data(region=region)
    await state.set_state(OrderStates.waiting_address_or_location)
    await call.message.edit_text(f"✓ Tanlandi: {region}\nEndi manzil kiriting yoki location yuboring:")
    await call.message.answer("Manzil yoki joylashuv yuboring:", reply_markup=ask_address_kb)

# ========== LOCATION & ADDRESS HANDLERS ==========
@dp.message(F.content_type == "location")
async def handle_location(message: Message, state: FSMContext):
    data = await state.get_data()
    lat = message.location.latitude
    lon = message.location.longitude
    # if we already have "destination" state, treat this as destination; otherwise as location
    if data.get("expecting_destination"):
        await state.update_data(destination={"lat": lat, "lon": lon})
        await state.set_state(OrderStates.waiting_confirm)
        await message.answer("✅ Manzil (destination) qabul qilindi. Tasdiqlang:", reply_markup=confirm_kb)
    else:
        await state.update_data(location={"lat": lat, "lon": lon})
        await state.set_state(OrderStates.waiting_confirm)
        await message.answer("✅ Joylashuv qabul qilindi. Tasdiqlang:", reply_markup=confirm_kb)

@dp.message(OrderStates.waiting_address_or_location, F.text.contains("Manzilni yozish"))
async def ask_address_text(message: Message, state: FSMContext):
    await state.set_state(OrderStates.waiting_address_text)
    await message.answer("📝 Manzilni yozing:", reply_markup=ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True
    ))

@dp.message(OrderStates.waiting_address_text, F.text)
async def address_text_handler(message: Message, state: FSMContext):
    txt = message.text.strip()
    if txt == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Buyurtma bekor qilindi.", reply_markup=main_menu)
        return
    await state.update_data(address=txt)
    await state.set_state(OrderStates.waiting_confirm)
    await message.answer(f"📍 Manzil: {txt}\n✅ Tasdiqlash yoki ❌ Bekor qilish", reply_markup=confirm_kb)

# ========== CONFIRM CALLBACK ==========
@dp.callback_query(F.data.startswith("confirm:"))
async def confirm_callback(call: CallbackQuery, state: FSMContext):
    await call.answer()
    yes_no = call.data.split(":")[1]
    if yes_no == "no":
        await state.clear()
        await call.message.edit_text("❌ Buyurtma bekor qilindi.")
        await call.message.answer("⬅️ Asosiy menyu", reply_markup=main_menu)
        return

    data = await state.get_data()
    # Narx hisoblash (asl logikani saqladim)
    if data.get("order_type") == "taxi":
        if data.get("location") and data.get("destination"):
            km = await get_distance_km(data["location"], data["destination"])
            price = int(TAXI_RATE_PER_KM * km)
        else:
            price = TAXI_RATE_PER_KM
    else:
        weight = data.get("cargo_weight", 1)
        price = CARGO_RATE_PER_KG * weight

    # Build payload matching OrderCreateSerializer fields
    payload = {
        "order_type": data.get("order_type"),
        "region": data.get("region"),
        "address_from": data.get("address") or "",
        # location/destination split into lat/lon as serializer expects
        "location_lat": (data.get("location") or {}).get("lat"),
        "location_lon": (data.get("location") or {}).get("lon"),
        "destination_lat": (data.get("destination") or {}).get("lat"),
        "destination_lon": (data.get("destination") or {}).get("lon"),
        "cargo_type": data.get("cargo_type"),
        "cargo_weight": data.get("cargo_weight"),
        "paid": data.get("paid", False),
    }

    # POST order
    try:
        r = await post_to_api(ORDERS_ENDPOINT, payload)
    except Exception:
        await call.message.edit_text("❌ API xatolik. Keyinroq urinib ko‘ring.")
        await state.clear()
        return

    if r.status_code in (200, 201):
        res_json = r.json()
        order_id = res_json.get("id") or res_json.get("order_id") or "—"
        await call.message.edit_text(f"✅ Buyurtma qabul qilindi!\nPrice: {price} so‘m\nOrder ID: {order_id}")
        # MATCHING DRIVER - pass user chat id
        user_chat_id = data.get("user_id") or call.from_user.id
        asyncio.create_task(match_driver(order_id, payload, chat_id=user_chat_id))
    else:
        # show server response for debugging
        await call.message.edit_text(f"❌ API xatolik: {r.status_code}\n{r.text}")
    await state.clear()

# ========== DRIVER-PASSENGER MATCHING ==========
async def match_driver(order_id, payload, chat_id: int):
    """
    Demo matching: top nearby drivers, wait DRIVER_TIMEOUT seconds for each.
    Sends message to user when driver accepts.
    """
    if not payload.get("location_lat") or not payload.get("location_lon"):
        await bot.send_message(chat_id, "📌 Manzil aniq kiritilmagan. Dispatcher bilan bog'lanamiz.")
        return

    drivers = [
        {"id": 1, "name": "Ali", "lat": payload["location_lat"], "lon": payload["location_lon"], "online": True},
        {"id": 2, "name": "Vali", "lat": payload["location_lat"] + 0.01, "lon": payload["location_lon"] + 0.01, "online": True}
    ]
    for driver in drivers:
        if not driver["online"]:
            continue
        # in real app: send message to driver telegram id
        await asyncio.sleep(DRIVER_TIMEOUT)
        accepted = True  # demo auto-accept
        if accepted:
            await bot.send_message(chat_id, f"✅ Haydovchi {driver['name']} buyurtmangizni qabul qildi.")
            break

# ========== FALLBACK ==========
@dp.message()
async def default_handler(message: Message, state: FSMContext):
    # normalize text to avoid emoji/whitespace mismatch
    text = (message.text or "").strip()
    # handle main menu commands without relying strictly on emoji
    if text.startswith("Haydovchini") or "Haydovchini baholash" in text:
        await rating_start(message, state)
        return
    if "Shikoyat" in text:
        await complaint_start(message, state)
        return
    if "Mening profilim" in text or "Profil" in text:
        await my_profile(message)
        return
    await message.answer("❗ Men bu xabarni tushunmadim. /start ni bosing.", reply_markup=main_menu)

# ========== SHIKOYAT HANDLER ==========
@dp.message(F.text.contains("Shikoyat"))
async def complaint_start(message: Message, state: FSMContext):
    await state.set_state(ComplaintStates.waiting_text)
    await message.answer("📝 Shikoyatingizni yozing:", reply_markup=ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]], resize_keyboard=True
    ))

@dp.message(ComplaintStates.waiting_text, F.text)
async def complaint_text(message: Message, state: FSMContext):
    txt = message.text.strip()
    if txt == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Shikoyat bekor qilindi.", reply_markup=main_menu)
        return

    payload = {"text": txt}
    try:
        r = await post_to_api(COMPLAINT_ENDPOINT, payload)
    except Exception:
        await message.answer("❌ API xatolik. Keyinroq urinib ko‘ring.")
        await state.clear()
        return

    if r.status_code in (200, 201):
        await message.answer("✅ Shikoyatingiz yuborildi. Rahmat!", reply_markup=main_menu)
    else:
        await message.answer(f"❌ Xatolik: {r.status_code} {r.text}", reply_markup=main_menu)
    await state.clear()

# ========== HAYDOVCHINI BAHOLASH ==========
@dp.message(F.text.contains("Haydovchini baholash"))
async def rating_start(message: Message, state: FSMContext):
    await state.set_state(RatingStates.waiting_score)
    await message.answer("⭐ Haydovchini baholash uchun 1–5 oralig‘ida raqam yuboring:")

@dp.message(RatingStates.waiting_score, F.text)
async def rating_score(message: Message, state: FSMContext):
    try:
        score = int(message.text)
    except Exception:
        await message.answer("❌ Iltimos 1–5 oralig‘ida raqam yuboring.")
        return
    if score < 1 or score > 5:
        await message.answer("❌ Faqat 1–5 oralig‘ida ball yuboring.")
        return

    await state.update_data(score=score)
    await state.set_state(RatingStates.waiting_comment)
    await message.answer("✍️ Fikr-mulohazangizni yozing:")

@dp.message(RatingStates.waiting_comment, F.text)
async def rating_comment(message: Message, state: FSMContext):
    data = await state.get_data()
    payload = {
        "score": data["score"],
        "comment": message.text.strip()
    }
    try:
        r = await post_to_api(RATING_ENDPOINT, payload)
    except Exception:
        await message.answer("❌ API xatolik. Keyinroq urinib ko‘ring.")
        await state.clear()
        return

    if r.status_code in (200, 201):
        await message.answer("✅ Rahmat! Fikringiz saqlandi.", reply_markup=main_menu)
    else:
        await message.answer(f"❌ Xatolik: {r.status_code} {r.text}", reply_markup=main_menu)
    await state.clear()

# ========== MENING PROFILIM ==========
@dp.message(F.text.contains("Mening profilim"))
async def my_profile(message: Message):
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(PROFILE_ENDPOINT, params={"user_id": message.from_user.id}, headers={"X-BOT-KEY": BOT_API_KEY})
    except Exception:
        await message.answer("❌ API bilan ulanishda xatolik.")
        return

    if r.status_code == 200:
        profile = r.json()
        txt = (
            f"👤 Profil:\n"
            f"ID: {profile.get('id')}\n"
            f"Ism: {profile.get('full_name')}\n"
            f"Telefon: {profile.get('phone')}\n"
            f"Rol: {profile.get('role')}\n"
            f"Buyurtmalar soni: {profile.get('orders_count', 0)}\n"
            f"Baholash: {profile.get('rating', '—')}"
        )
        await message.answer(txt, reply_markup=main_menu)
    else:
        await message.answer("❌ Profil topilmadi. Iltimos, ro‘yxatdan o‘ting.", reply_markup=main_menu)

# ========== RUN ==========
async def main():
    logger.info("Bot starting...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
