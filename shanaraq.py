import asyncio
import logging
import json
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN", "8287222132:AAHVfUNw_Pi5yVGvq-FLn6GKDYidnAYvO6I")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8053604898"))

bot = Bot(BOT_TOKEN)
dp = Dispatcher()

GROUPS_FILE = "groups.json"

# Reklama o'zgaruvchilari
ad_text = "Такси хизмети арзан хам тез сапали🚕"
ad_image = None
ad_interval = 18  # 30 min

# FSM holatlar
class States(StatesGroup):
    wait_text = State()
    wait_image = State()
    wait_interval = State()


# Guruh fayl funksiyalari
def load_groups():
    if os.path.exists(GROUPS_FILE):
        try:
            return json.load(open(GROUPS_FILE, "r", encoding="utf-8"))
        except:
            return []
    return []

def save_groups(groups):
    json.dump(groups, open(GROUPS_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


GROUP_IDS = load_groups()
last_ads = {gid: None for gid in GROUP_IDS}


async def add_group(chat_id):
    if chat_id not in GROUP_IDS:
        GROUP_IDS.append(chat_id)
        last_ads[chat_id] = None
        save_groups(GROUP_IDS)
        logging.info(f"Guruh qo'shildi: {chat_id}")


# /start
@dp.message(Command("start"))

async def cmd_start(message: Message):
    if message.chat.type in ["group", "supergroup"]:
        member = await bot.get_chat_member(message.chat.id, message.from_user.id)
        if member.status in ["administrator", "creator"]:
            await add_group(message.chat.id)
            await message.answer("Реклама бот бул группа ушин активлестирилди!")
        else:
            await message.answer("Тек админлергана пайдалана алади!")
    else:
        await message.answer("Бул буйрик группаларда истейди!")


# Admin panel
def admin_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✏ Хабар текст озгертиру")],
            [KeyboardButton(text="🖼 Хабарга фото косу")],
            [KeyboardButton(text="⏱ Реклама хабар уактин белгилеу")],
            [KeyboardButton(text="▶ Хазир жберу (тест ушин)")],
        ],
        resize_keyboard=True
    )


@dp.message(Command("panel"))
async def panel_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer("Admin panel:", reply_markup=admin_keyboard())


# --- MATN O‘ZGARTIRISH ---
@dp.message(F.text == "✏ Хабар текст озгертиру")
async def edit_text(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.wait_text)
    await message.answer("Таза хабар рекламасин жазин:")
    

@dp.message(States.wait_text)
async def save_text(message: Message, state: FSMContext):
    global ad_text
    ad_text = message.text
    await state.clear()
    await message.answer("✔ Жаналанди!")


# --- RASM O‘ZGARTIRISH ---
@dp.message(F.text == "🖼 Хабарга фото косу")
async def edit_image(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.wait_image)
    await message.answer("Таза фото таслан:")


@dp.message(States.wait_image, F.photo)
async def save_image(message: Message, state: FSMContext):
    global ad_image
    ad_image = message.photo[-1].file_id
    await state.clear()
    await message.answer("✔ Фото жаналанди")


# --- VAQT O‘ZGARTIRISH ---
@dp.message(F.text == "⏱ Реклама хабар уактин белгилеу")
async def edit_time(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(States.wait_interval)
    await message.answer("Жана уакт сазламасин жазин секундлар менен (меселен: 600):")


@dp.message(States.wait_interval)
async def save_time(message: Message, state: FSMContext):
    global ad_interval
    try:
        ad_interval = int(message.text)
        await message.answer(f"✔ Уакт сазланди: {ad_interval} sec")
    except:
        await message.answer("Кателик!!!")
    await state.clear()


# --- HOZIR YUBORISH ---
@dp.message(F.text == "▶ Хазир жберу (тест ушин)")
async def send_now(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
    await send_ad_to_all()
    await message.answer("Жиберип!")


# --- REKLAMA YUBORISH ---
async def send_ad_to_all():
    global GROUP_IDS
    for gid in GROUP_IDS.copy():

        # Avvalgi reklama o‘chiriladi
        if last_ads.get(gid):
            try:
                await bot.delete_message(gid, last_ads[gid])
            except:
                pass

        try:
            # Yangi reklama
            if ad_image:
                msg = await bot.send_photo(gid, ad_image, caption=ad_text)
            else:
                msg = await bot.send_message(gid, ad_text)

            last_ads[gid] = msg.message_id

        except Exception as e:
            logging.error(f"{gid} ga yuborishda xato: {e}")
            GROUP_IDS.remove(gid)
            save_groups(GROUP_IDS)


# --- SCHEDULER ---
# --- SCHEDULER ---
async def scheduler():
    global ad_interval
    while True:
        await send_ad_to_all()
        await asyncio.sleep(ad_interval)



async def on_startup():
    asyncio.create_task(scheduler())
    logging.info("Scheduler ishga tushdi!")


async def main():
    await on_startup()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
