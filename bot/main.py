# bot/main.py
import os
import sys
import django
import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from asgiref.sync import sync_to_async

# --- Django setup ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "home.settings")
django.setup()

from django.conf import settings
from orders.models import Driver, Order

# --- Config ---
BOT_API_KEY = getattr(settings, "BOT_API_KEY", "7507781944:AAHjnNCdOsiN26zWPJIPQsYD-dVMfz4QZ7E")
ADMIN_TELEGRAM_ID = getattr(settings, "ADMIN_TELEGRAM_ID", 6566509685)

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_API_KEY)
dp = Dispatcher(storage=MemoryStorage())

# --- Constants & Keyboards ---
REGIONS = ["Toshkent", "Andijon", "Farg'ona", "Namangan",
           "Samarqand", "Buxoro", "Xorazm", "Navoiy",
           "Qashqadaryo", "Surxondaryo", "Jizzax", "Sirdaryo"]

def regions_kb(prefix: str) -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(text=r, callback_data=f"{prefix}:{r}") for r in REGIONS]
    rows = [buttons[i:i+3] for i in range(0, len(buttons), 3)]
    return InlineKeyboardMarkup(inline_keyboard=rows)

def pax_kb(prefix: str="pax") -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(text=str(i), callback_data=f"{prefix}:{i}") for i in range(1,6)]
    return InlineKeyboardMarkup(inline_keyboard=[buttons])

def yes_no_kb(prefix: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Ha", callback_data=f"{prefix}:yes"),
                                                 InlineKeyboardButton(text="❌ Yo'q", callback_data=f"{prefix}:no")]])

def rating_kb(order_id: int) -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(text=f"{i}⭐", callback_data=f"rate:{order_id}:{i}") for i in range(1,6)]
    return InlineKeyboardMarkup(inline_keyboard=[buttons])

# --- FSM States ---
class PassengerState(StatesGroup):
    from_region = State()
    to_region = State()
    pax = State()
    name = State()
    phone = State()
    confirm = State()

class DriverState(StatesGroup):
    name = State()
    car_model = State()
    car_plate = State()
    phone = State()
    wait_admin = State()
    set_start = State()
    set_end = State()

# --- Start Command ---
@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🧑 Yo‘lovchi", callback_data="role:passenger"),
                                                InlineKeyboardButton(text="🚖 Haydovchi", callback_data="role:driver")]])
    await state.clear()
    await message.answer("Xush kelibsiz! Rolni tanlang:", reply_markup=kb)

# --- Role Selection ---
@dp.callback_query(F.data.startswith("role:"))
async def role_select(call: CallbackQuery, state: FSMContext):
    role = call.data.split(":",1)[1]
    if role == "passenger":
        await call.message.answer("Qayerdan ketasiz?", reply_markup=regions_kb("from"))
        await state.set_state(PassengerState.from_region)
    else:
        await call.message.answer("Ismingizni yuboring (to'liq):")
        await state.set_state(DriverState.name)
    await call.answer()

# --- Passenger Flow ---
@dp.callback_query(F.data.startswith("from:"), PassengerState.from_region)
async def passenger_from(call: CallbackQuery, state: FSMContext):
    region = call.data.split(":",1)[1]
    await state.update_data(from_region=region)
    await call.message.answer("Qayerga borasiz?", reply_markup=regions_kb("to"))
    await state.set_state(PassengerState.to_region)
    await call.answer()

@dp.callback_query(F.data.startswith("to:"), PassengerState.to_region)
async def passenger_to(call: CallbackQuery, state: FSMContext):
    region = call.data.split(":",1)[1]
    await state.update_data(to_region=region)
    await call.message.answer("Nechi kishi borasiz?", reply_markup=pax_kb("pax"))
    await state.set_state(PassengerState.pax)
    await call.answer()

@dp.callback_query(F.data.startswith("pax:"), PassengerState.pax)
async def passenger_pax(call: CallbackQuery, state: FSMContext):
    pax = int(call.data.split(":",1)[1])
    await state.update_data(pax=pax)
    await call.message.answer("Ismingizni yuboring (matn):")
    await state.set_state(PassengerState.name)
    await call.answer()

@dp.message(PassengerState.name)
async def passenger_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await msg.answer("Telefon raqamingizni yuboring (masalan +998901234567):")
    await state.set_state(PassengerState.phone)

@dp.message(PassengerState.phone)
async def passenger_phone(msg: Message, state: FSMContext):
    phone = msg.text.strip()
    data = await state.get_data()
    order = await sync_to_async(Order.objects.create)(
        passenger_telegram=msg.from_user.id,
        passenger_name=data["name"],
        passenger_phone=phone,
        from_region=data["from_region"],
        to_region=data["to_region"],
        pax_count=data["pax"],
        bag=False,
        price=0
    )
    await state.update_data(order_id=order.id)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="50000", callback_data="price:50000"),
         InlineKeyboardButton(text="75000", callback_data="price:75000"),
         InlineKeyboardButton(text="100000", callback_data="price:100000")],
        [InlineKeyboardButton(text="🔤 Boshqa (kiriting)", callback_data="price:custom")]
    ])
    await msg.answer("Iltimos yo‘l haqini tanlang yoki kiriting:", reply_markup=kb)
    await state.set_state(PassengerState.confirm)

@dp.callback_query(F.data.startswith("price:"), PassengerState.confirm)
async def passenger_price(call: CallbackQuery, state: FSMContext):
    val = call.data.split(":",1)[1]
    data = await state.get_data()
    order = await sync_to_async(Order.objects.get)(id=data["order_id"])
    if val == "custom":
        await call.message.answer("Iltimos narxni raqam bilan yozing (masalan 45000):")
    else:
        order.price = int(val)
        await sync_to_async(order.save)()
        await call.message.answer(f"✅ Buyurtma saqlandi. ID: {order.id}\nBiz haydovchilarga xabar yuboramiz.")
        await matching_drivers(order)
    await call.answer()

@dp.message(PassengerState.confirm)
async def passenger_price_custom(msg: Message, state: FSMContext):
    if not msg.text.isdigit():
        await msg.answer("Iltimos faqat raqam kiriting.")
        return
    data = await state.get_data()
    order = await sync_to_async(Order.objects.get)(id=data["order_id"])
    order.price = int(msg.text.strip())
    await sync_to_async(order.save)()
    await msg.answer(f"✅ Buyurtma saqlandi. ID: {order.id}\nBiz haydovchilarga xabar yuboramiz.")
    await matching_drivers(order)
    await state.clear()

async def matching_drivers(order: Order):
    drivers = await sync_to_async(list)(
        Driver.objects.filter(
            is_approved=True,
            start_region=order.from_region,
            end_region=order.to_region
        )
    )

    async def notify_driver(drv):
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Qabul qilaman ✅", callback_data=f"accept:{order.id}:{drv.id}")]
        ])
        try:
            await bot.send_message(
                drv.telegram_id,
                f"✅ Yangi yo‘lovchi: {order.passenger_name}\n"
                f"{order.from_region} → {order.to_region}\n"
                f"Narx: {order.price} so‘m\nTel: {order.passenger_phone}",
                reply_markup=kb
            )
        except Exception as e:
            logging.error(f"Haydovchiga xabar yuborishda xatolik: {drv.telegram_id}, {e}")

    await asyncio.gather(*[notify_driver(drv) for drv in drivers])

# --- Driver Flow ---
@dp.message(DriverState.name)
async def driver_name(msg: Message, state: FSMContext):
    await state.update_data(name=msg.text.strip())
    await msg.answer("Mashina turi (masalan: Nexia, Matiz):")
    await state.set_state(DriverState.car_model)

@dp.message(DriverState.car_model)
async def driver_car_model(msg: Message, state: FSMContext):
    await state.update_data(car_model=msg.text.strip())
    await msg.answer("Mashina raqamini kiriting (plate):")
    await state.set_state(DriverState.car_plate)

@dp.message(DriverState.car_plate)
async def driver_car_plate(msg: Message, state: FSMContext):
    await state.update_data(car_plate=msg.text.strip())
    await msg.answer("Telefon raqamingizni yuboring:")
    await state.set_state(DriverState.phone)

@dp.message(DriverState.phone)
async def driver_phone(msg: Message, state: FSMContext):
    data = await state.get_data()
    driver, created = await sync_to_async(Driver.objects.get_or_create)(
        telegram_id=msg.from_user.id,
        defaults={
            "full_name": data["name"],
            "phone": msg.text.strip(),
            "car_model": data.get("car_model",""),
            "car_plate": data.get("car_plate",""),
            "is_approved": False
        }
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Tasdiqlash ✅", callback_data=f"admin_approve:{driver.id}"),
                                                InlineKeyboardButton(text="Rad etish ❌", callback_data=f"admin_reject:{driver.id}")]])
    admin_text = (f"Yangi haydovchi arizasi:\n\nID: {driver.id}\nIsm: {driver.full_name}\nTelefon: {driver.phone}\n"
                  f"Model: {driver.car_model}\nPlate: {driver.car_plate}\nTelegram: {driver.telegram_id}\n\nIltimos tasdiqlang yoki rad eting.")
    try:
        await bot.send_message(ADMIN_TELEGRAM_ID, admin_text, reply_markup=kb)
        await msg.answer("✅ Arizangiz adminga yuborildi. Tasdiqlansin, sizga xabar beriladi.")
    except Exception:
        await msg.answer("Xatolik: adminga xabar yuborilmadi. Admin ID ni tekshiring.")
    await state.clear()

# --- Admin Approve/Reject ---
@dp.callback_query(F.data.startswith("admin_approve:"))
async def admin_approve(call: CallbackQuery):
    if call.from_user.id != ADMIN_TELEGRAM_ID:
        await call.answer("Sizda ruxsat yo'q.")
        return
    drv_id = int(call.data.split(":",1)[1])
    driver = await sync_to_async(Driver.objects.get)(id=drv_id)
    driver.is_approved = True
    await sync_to_async(driver.save)()
    await call.message.edit_text(f"{driver.full_name} tasdiqlandi.")
    await call.answer("Haydovchi tasdiqlandi.")

@dp.callback_query(F.data.startswith("admin_reject:"))
async def admin_reject(call: CallbackQuery):
    if call.from_user.id != ADMIN_TELEGRAM_ID:
        await call.answer("Sizda ruxsat yo'q.")
        return
    drv_id = int(call.data.split(":",1)[1])
    driver = await sync_to_async(Driver.objects.get)(id=drv_id)
    driver.is_approved = False
    await sync_to_async(driver.save)()
    await call.message.edit_text(f"{driver.full_name} rad etildi.")
    await call.answer("Haydovchi rad etildi.")

# --- Driver Accept Order ---
@dp.callback_query(F.data.startswith("accept:"))
async def driver_accept(call: CallbackQuery):
    _, order_id_str, driver_id_str = call.data.split(":")
    order = await sync_to_async(Order.objects.get)(id=int(order_id_str))
    driver = await sync_to_async(Driver.objects.get)(id=int(driver_id_str))
    order.driver = driver
    order.status = "accepted"
    await sync_to_async(order.save)()
    await call.message.edit_text("✅ Buyurtma qabul qilindi.")
    await bot.send_message(order.passenger_telegram, f"🚖 Haydovchi {driver.full_name} sizni olib ketadi. Tel: {driver.phone}")

# --- Run Bot ---
if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
