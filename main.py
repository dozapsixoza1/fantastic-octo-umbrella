import discord
from discord.ext import commands
import json
import os
import random
import datetime

# --- КОНФИГУРАЦИЯ ---
TOKEN = 'MTQ2MjM2OTk0ODkzNTUyMDM2Mw.G7Rds7.YK8bvi3vImRZVSP_9htrBc0py4BOj4fvfjr7cI'  # Твой токен с сайта Discord
PREFIX = '/'               # Префикс команд
CURRENCY = '🍪'            # Значок валюты
START_BALANCE = 100        # Начальный баланс новичка

# Включаем все интенты (права)
intents = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=intents)
bot.remove_command('help') # Удаляем стандартный help, чтобы сделать свой красивый

# Имя файла для базы данных
DB_FILE = "server_data.json"

# --- СИСТЕМА ДАННЫХ (Загрузка/Сохранение) ---
def load_data():
    if not os.path.exists(DB_FILE):
        return {}
    with open(DB_FILE, 'r') as f:
        return json.load(f)

def save_data(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# Глобальная переменная с данными пользователей
users = load_data()

# Функция получения/создания пользователя
def get_user(user_id):
    str_id = str(user_id)
    if str_id not in users:
        users[str_id] = {
            "balance": START_BALANCE,
            "xp": 0,
            "level": 1,
            "inventory": []
        }
    return users[str_id]

# --- СОБЫТИЯ ---

@bot.event
async def on_ready():
    print(f'🔥 Бот {bot.user.name} загружен!')
    print(f'ID: {bot.user.id}')
    print('------')
    await bot.change_presence(activity=discord.Game(name=f"Раздаю {CURRENCY} | {PREFIX}help"))

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # Логика уровней и денег за общение
    user = get_user(message.author.id)
    
    # Даем немного опыта и денег за каждое сообщение (рандомно)
    user["xp"] += random.randint(5, 15)
    user["balance"] += random.randint(1, 3)
    
    # Проверка повышения уровня
    xp_needed = user["level"] * 100
    if user["xp"] >= xp_needed:
        user["level"] += 1
        user["xp"] = 0
        user["balance"] += 50 # Бонус за уровень
        await message.channel.send(f"🎉 {message.author.mention}, поздравляю! Ты поднял уровень до **{user['level']}** и получил 50 {CURRENCY}!")

    save_data(users) # Сохраняем прогресс

    await bot.process_commands(message)

# --- ЭКОНОМИКА ---

@bot.command(aliases=['bal', 'money'])
async def balance(ctx, member: discord.Member = None):
    """Посмотреть баланс"""
    if member is None:
        member = ctx.author
    user = get_user(member.id)
    
    embed = discord.Embed(title=f"Кошелек {member.name}", color=0xf1c40f)
    embed.add_field(name="Баланс", value=f"{user['balance']} {CURRENCY}", inline=True)
    embed.add_field(name="Уровень", value=f"{user['level']} (XP: {user['xp']})", inline=True)
    await ctx.send(embed=embed)

@bot.command()
@commands.cooldown(1, 3600, commands.BucketType.user) # Раз в час
async def work(ctx):
    """Поработать (раз в час)"""
    user = get_user(ctx.author.id)
    earnings = random.randint(20, 100)
    user["balance"] += earnings
    save_data(users)
    
    jobs = ["помыл посуду", "написал код", "выгулял собаку", "помог админу", "продал старый хлам"]
    await ctx.send(f"🔨 Ты {random.choice(jobs)} и заработал **{earnings} {CURRENCY}**!")

@work.error
async def work_error(ctx, error):
    if isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"⏳ Эй, работяга! Отдохни еще {round(error.retry_after // 60)} минут.")

@bot.command()
@commands.cooldown(1, 86400, commands.BucketType.user) # Раз в 24 часа
async def daily(ctx):
    """Ежедневная награда"""
    user = get_user(ctx.author.id)
    reward = 200
    user["balance"] += reward
    save_data(users)
    await ctx.send(f"☀️ Ежедневный бонус! Ты получил **{reward} {CURRENCY}**.")

@bot.command()
async def give(ctx, member: discord.Member, amount: int):
    """Передать деньги другому игроку"""
    if amount <= 0:
        await ctx.send("Нельзя передать 0 или отрицательное число!")
        return
    
    sender = get_user(ctx.author.id)
    receiver = get_user(member.id)
    
    if sender["balance"] < amount:
        await ctx.send("У тебя недостаточно средств!")
        return
        
    sender["balance"] -= amount
    receiver["balance"] += amount
    save_data(users)
    
    await ctx.send(f"💸 {ctx.author.mention} перевел {member.mention} **{amount} {CURRENCY}**!")

@bot.command()
async def slots(ctx, amount: int):
    """Сыграть в казино (ставка)"""
    user = get_user(ctx.author.id)
    
    if amount <= 0:
        await ctx.send("Ставка должна быть больше 0!")
        return
    if user["balance"] < amount:
        await ctx.send("У тебя не хватает денег на ставку!")
        return

    slots = ['🍒', '🍋', '🍇', '💎', '7️⃣']
    result = [random.choice(slots) for _ in range(3)]
    
    await ctx.send(f"🎰 | {' '.join(result)} |")
    
    if result[0] == result[1] == result[2]:
        win = amount * 5
        user["balance"] += win
        await ctx.send(f"JACKPOT! Ты выиграл **{win} {CURRENCY}**!")
    elif result[0] == result[1] or result[1] == result[2] or result[0] == result[2]:
        win = amount * 2
        user["balance"] += win
        await ctx.send(f"Хорошо! Две совпали. Ты выиграл **{win} {CURRENCY}**!")
    else:
        user["balance"] -= amount
        await ctx.send(f"Не повезло... Ты проиграл **{amount} {CURRENCY}**.")
    
    save_data(users)

@bot.command()
async def shop(ctx):
    """Магазин ролей"""
    embed = discord.Embed(title="🛒 Магазин сервера", description="Напиши `!buy <номер>` чтобы купить", color=0x00ff00)
    # Пример товаров. Ты можешь добавить свои.
    # ВАЖНО: Роли с такими названиями должны существовать на сервере!
    embed.add_field(name="1. Роль 'VIP'", value=f"5000 {CURRENCY}", inline=False)
    embed.add_field(name="2. Роль 'Богач'", value=f"10000 {CURRENCY}", inline=False)
    embed.add_field(name="3. Роль 'Печенька'", value=f"1000 {CURRENCY}", inline=False)
    await ctx.send(embed=embed)

@bot.command()
async def buy(ctx, item_number: int):
    """Купить предмет из магазина"""
    user = get_user(ctx.author.id)
    role = None
    cost = 0
    
    # Настройка цен и ролей (Названия ролей должны совпадать с сервером!)
    if item_number == 1:
        role_name = "VIP"
        cost = 5000
    elif item_number == 2:
        role_name = "Богач"
        cost = 10000
    elif item_number == 3:
        role_name = "Печенька"
        cost = 1000
    else:
        await ctx.send("Такого товара нет!")
        return

    # Проверка денег
    if user["balance"] < cost:
        await ctx.send(f"Не хватает денег! Нужно {cost} {CURRENCY}")
        return

    # Выдача роли
    role_obj = discord.utils.get(ctx.guild.roles, name=role_name)
    if not role_obj:
        await ctx.send(f"Ошибка: Роль '{role_name}' не найдена на сервере. Скажи админу создать её!")
        return
    
    if role_obj in ctx.author.roles:
        await ctx.send("У тебя уже есть эта роль!")
        return

    user["balance"] -= cost
    await ctx.author.add_roles(role_obj)
    save_data(users)
    await ctx.send(f"🛍️ Успешная покупка! Ты получил роль **{role_name}**.")

# --- РАЗВЛЕЧЕНИЯ И RP ---

@bot.command()
async def hug(ctx, member: discord.Member):
    """Обнять кого-то"""
    gifs = [
        "https://media.giphy.com/media/3M4NpbLCTxBqU/giphy.gif",
        "https://media.giphy.com/media/lrr9rHuoJOE0w/giphy.gif"
    ]
    embed = discord.Embed(description=f"**{ctx.author.name}** крепко обнимает **{member.name}**! 🤗", color=0xffc0cb)
    embed.set_image(url=random.choice(gifs))
    await ctx.send(embed=embed)

@bot.command()
async def kiss(ctx, member: discord.Member):
    """Поцеловать кого-то"""
    embed = discord.Embed(description=f"**{ctx.author.name}** поцеловал **{member.name}**! 💋", color=0xff0000)
    embed.set_image(url="https://media.giphy.com/media/FqBTvSNjNzeZG/giphy.gif")
    await ctx.send(embed=embed)

@bot.command(aliases=['8ball'])
async def ball(ctx, *, question):
    """Магический шар"""
    responses = ["Бесспорно", "Предрешено", "Никаких сомнений", "Определённо да", "Можешь быть уверен", 
                 "Мне кажется - да", "Вероятнее всего", "Хорошие перспективы", "Знаки говорят - да", "Да", 
                 "Пока не ясно, попробуй снова", "Спроси позже", "Лучше не рассказывать", "Сейчас нельзя предсказать", 
                 "Сконцентрируйся и спроси опять", "Даже не думай", "Мой ответ - нет", "По моим данным - нет", 
                 "Перспективы не очень", "Весьма сомнительно"]
    await ctx.send(f"🎱 Вопрос: {question}\n🔮 Ответ: {random.choice(responses)}")

# --- МОДЕРАЦИЯ ---

@bot.command()
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason=None):
    """Кикнуть участника"""
    await member.kick(reason=reason)
    await ctx.send(f"👞 {member.name} был выгнан. Причина: {reason}")

@bot.command()
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason=None):
    """Забанить участника"""
    await member.ban(reason=reason)
    await ctx.send(f"🔨 {member.name} получил бан. Причина: {reason}")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def clear(ctx, amount: int):
    """Очистить сообщения"""
    await ctx.channel.purge(limit=amount + 1)
    await ctx.send(f"🧹 Удалено {amount} сообщений.", delete_after=3)

# --- ИНФО ---

@bot.command()
async def help(ctx):
    """Красивый список команд"""
    embed = discord.Embed(title="📜 Команды Бота", description="Список доступных команд", color=0x3498db)
    
    embed.add_field(name="💰 Экономика", value="`!balance`, `!work`, `!daily`, `!give`, `!shop`, `!buy`", inline=False)
    embed.add_field(name="🎲 Игры", value="`!slots <ставка>`, `!8ball <вопрос>`", inline=False)
    embed.add_field(name="🎭 RP", value="`!hug`, `!kiss`", inline=False)
    embed.add_field(name="🛡️ Админ", value="`!kick`, `!ban`, `!clear`", inline=False)
    
    await ctx.send(embed=embed)

# Запуск
bot.run(TOKEN)
