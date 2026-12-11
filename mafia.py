from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ChatPermissions
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from telegram.error import BadRequest, Forbidden
import collections
import asyncio
import random
import json
import os
import io
import time


BOT_TOKEN = "bot_token" # bot token
ADMINS = [] # admins id list
DB_PATH = "db.json" # .json file

daytime = 30
nighttime = 60
votingtime = 60
role_names = {
            "mafia": "🤵🏻 mafia",
            "don": "🦹 don",
            "doctor": "👨‍⚕️ doktor",
            "sherif": "🕵️‍♂️ komissar",
            "villager": "👨‍🌾 tinish xaliq"   
        }

#databaaaseeeeeee
def load_db():
    try:
        with open(DB_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            data.setdefault("users", {})
            return data
    except Exception:
        return {"users": {}}

def save_db(data):
    try:
        with open("db.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except PermissionError:
        pass

db = load_db()

def ensure_db_exists(update: Update):
    if update.effective_user:
        user_obj = update.effective_user
        uid = str(user_obj.id)
        if "users" not in db:
            db["users"] = {}
        
        if uid not in db["users"]:
            db["users"][uid] = {
                "id": user_obj.id,
                "username": user_obj.username,
                "nickname": user_obj.first_name,
                "pts": 0,
                "coins": 0,
                "prot": 0,
                "fakeid": 0
            }
            save_db(db)

    if update.effective_chat and update.effective_chat.type in ["group", "supergroup"]:
        group_id = str(update.effective_chat.id)
        if "groups" not in db:
            db["groups"] = {}
            
        if group_id not in db["groups"]:
            db["groups"][group_id] = {
                "status": "none",
                "last_night_actions":{
                    "died": [],
                    "gotcured": "",
                    "gotchecked": ""
                },

                "players":{
                    "deads": {},
                    "alives":{},
                },

                "roles":{
                    "don": "",
                    "mafias": [],
                    "sherif": "",
                    "doctor": "",
                    "villagers": []
                },

                "reg_id": "",
                "starter": "",
                "last_voting_msg": "" 
            }
            save_db(db)

def get_total_users():
    return len(db.get("users", {}))

def get_all_user_ids():
    return [u["id"] for u in db.get("users", {}).values()]



#bot funcs
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ensure_db_exists(update)
    user_obj = update.effective_user
    args = context.args

    #player register to game
    if args and "join" in args[0] and update.effective_chat.type == "private":
        group_id = args[0].split("join")[1]
        
        if db["groups"].get(group_id, {}).get("status") != "reg":
            await update.message.reply_text("🚫 Gruppada dizim bolip atirgan joq")
            return

        if str(user_obj.id) not in db["groups"][group_id]["players"]["alives"]:
            db["groups"][group_id]["players"]["alives"][str(user_obj.id)] = {
                "nickname": db["users"][str(user_obj.id)]["nickname"],
                "role": ""
            }
            
            save_db(db)
            await update.message.reply_text("✅ Oyinga qosildin. Malades")

            names = []
            for p_id in db["groups"][group_id]["players"]["alives"]:
                names.append(db["groups"][group_id]["players"]["alives"][p_id]["nickname"])
            
            player_list_text = ", ".join(names)
            
            text = (
                f"🎭 Mafia oyinga registraciya baslandi! 🎭\n\n"
                f"👤 Baslawshi: {db['users'][db['groups'][group_id]['starter']]['nickname']}\n"
                f"🎮 Hamme qosilsa /startgame komandasin berin.\n\n"
                f"👥 Oyinshilar sani: {len(db['groups'][group_id]['players']['alives'])}\n"
                f"📋 Dizim: {player_list_text}"
            )
            keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("Qosiliw", url=f"https://t.me/qqshamafiabot?start=join{group_id}")]])
            
            try:
                await context.bot.edit_message_text(
                    chat_id=group_id, 
                    message_id=db["groups"][group_id]["reg_id"], 
                    text=text, 
                    parse_mode="HTML",
                    reply_markup=keyboard
                )
            except Exception:
                pass
        else:
            await update.message.reply_text("🙌 Qashshan kirip boldin. Bir marte kirsen jetedi.")
        return
    
    #regular usage
    if not args:
        if update.effective_chat.type in ["group", "supergroup"]:
            group_id = str(update.effective_chat.id)
            try: 
                await update.message.delete()
            except Exception:
                pass
        else:
            keyboard = [
                [
                    InlineKeyboardButton("👤 Menin profilim", callback_data="myprofile"),
                    InlineKeyboardButton("🔝 TOP Oyinshilar", callback_data="top10")
                ],
                [InlineKeyboardButton("🛒 Dukan", callback_data="shop")],
                [InlineKeyboardButton("ℹ️ Info/Support", callback_data="info")],
            ]
            text = "🎛 Tomendegi menyudan paydalanin:"

            if update.message:
                await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
            elif update.callback_query:
                await update.callback_query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
        return

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = update.effective_user.id
    group_id = str(query.message.chat.id)
    user = db["users"][str(user_id)]


    if data == "myprofile":
        user = db["users"][str(user_id)]
        keyboard = [
            [InlineKeyboardButton("✏️ Nickname ozgertiw", callback_data="change_nick")],
            [InlineKeyboardButton("💰 Coin satip aliw", callback_data="buy_coin")],
            [InlineKeyboardButton("🔙 Artqa", callback_data="back_to_start")]
        ]
        await query.edit_message_text(
            f"👤 Oyinshi profili:\n\n"
            f"📛 Nickname: {user.get("nickname")}\n"
            f"🆔 ID: {user.get("id")}\n"
            f"💰 Coinlar: {user.get("coins")}\n"
            f"🏆 Ochkolar: {user.get("pts")}\n",
            reply_markup=InlineKeyboardMarkup(keyboard)
            )
        return

    if data == "change_nick":
        context.user_data["nick_change_mode"] = True
        try:
            await query.edit_message_text(
                "✏️ Jana nickname jiber:",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🚫 Biykarlaw", callback_data="back_to_start")]])
            )
        except Exception:
            pass
        return

    if data == "info":
        keyboard = [
            [InlineKeyboardButton("💬 Usinis/pikir jollaw", url="https://t.me/veetick")],
            [InlineKeyboardButton("🔙 Artqa", callback_data="back_to_start")]
        ]
        await query.edit_message_text(
            "Kadimgi mafia emes. Uqsaydi, biraq odan jaqsiraq"
            "Qosimsha magliwmat endi qosaman :)))\n\n"
            "Oyin @veetick tarepinen islep shigildi :)",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    if data == "back_to_start":
        await start(update, context)
        return

async def nick_change(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data["nick_change_mode"]:
        text = update.message.text
        user = db["users"][str(update.effective_user.id)]
        user["nickname"] = text
        save_db(db)
        await update.message.reply_text(
            f"✅ Nickname'in ozgerdi. Jana nickname: {text}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Artqa", callback_data="back_to_start" )]])
        )
        context.user_data["nick_change_mode"] = False
        return



#game starting
async def register(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ensure_db_exists(update)
    chat_id = update.effective_chat.id
    message_id = update.message.message_id

    chat_type = update.effective_chat.type
    
    if chat_type not in ["group", "supergroup"]:
        await update.message.reply_text("❗️ Registraciya tek gruppada isleydi.")
        return
    if db["groups"].get(str(update.effective_chat.id), {}).get("status") == "reg":
        await update.message.delete()
        return

    group_id = str(update.effective_chat.id)
    user_obj = update.effective_user

    db["groups"][group_id] = {
        "status": "none",
        "players": {
            "alives": {},
            "deads": {}
        },
        "last_night_actions": {
            "gotkilled": "",
            "gotcured": "",
            "gotchecked": "",
            "gotshot": ""
        },
        "roles":{
            "don": "",
            "mafias": [],
            "sherif": "",
            "doctor": "",
            "villagers": []
        },
        "reg_id": None,
        "starter": f"{str(user_obj.id)}",
        "last_voting_msg": None
    }

    if db["groups"][group_id]["status"] == "reg":
        try:
            await update.message.delete()
        except Exception:
            pass
        return
    
    db["groups"][group_id]["status"] = "reg"

    
    text = (
            f"🎭 Mafia oyinga registraciya baslandi! 🎭\n\n"
            f"👤 Baslawshi: {db['users'][db['groups'][group_id]['starter']]['nickname']}\n"
            f"🎮 Hamme qosilsa /startgame komandasin berin.\n\n"
            f"👥 Oyinshilar sani: {len(db['groups'][group_id]['players']['alives'])}\n"
            f"📋 Dizim: "
    )
    
    
    keyboard = InlineKeyboardMarkup([[
        InlineKeyboardButton("➕ Qosiliw", url=f"https://t.me/qqshamafiabot?start=join{group_id}")
    ]])

    sent_msg = await update.message.reply_text(text, reply_markup=keyboard)
    db["groups"][group_id]["reg_id"] = sent_msg.message_id
    save_db(db)

    #delete /register comm
    try:
        await context.bot.delete_message(chat_id=chat_id, message_id=message_id)
    except Exception:
        pass
    return

async def cancel_reg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    group_id = str(update.effective_chat.id)
    if db["groups"][group_id]["status"] != "reg":
        try:
            await update.message.delete()
        except Exception:
            pass
        return
    if str(db["users"][str(update.effective_user.id)]["id"]) != db["groups"][group_id]["starter"]:
        try:
            await update.message.delete()
        except Exception:
            pass
        return
    if db["groups"][group_id]["status"] == "reg":
        db["groups"][group_id] = {
            "status": "none",
            "players": {
                "alives": {},
                "deads": {}
            },
            "last_night_actions": {
                "gotkilled": "",
                "gotcured": "",
                "gotchecked": "",
                "gotshot": ""
            },
            "roles":{
                "don": "",
                "mafias": [],
                "sherif": "",
                "doctor": "",
                "villagers": []
            },
            "reg_id": None,
            "starter": "",
            "last_voting_msg": None
        }
        save_db(db)
        await update.message.reply_text("✅ Registraciya biykarlandi")
        return

async def startgame(update: Update, context: ContextTypes.DEFAULT_TYPE):
    group_id = str(update.effective_chat.id)
    if db["groups"][group_id]["status"] != "reg":
        await update.message.reply_text(
            "🚫 Oyinshilar dizimi joooq ele. /register qilin"
        )
    if db["groups"][group_id]["status"] == "reg":
        if str(db["users"][str(update.effective_user.id)]["id"]) != db["groups"][group_id]["starter"]:
            await update.message.reply_text(
                f"❗️ Oyindi tek baslawshi ({db['users'][str(db['groups'][group_id]['starter'])]['nickname']}) baslay aladi."
            )
        else:
            #delete register msg
            await context.bot.delete_message(
                chat_id=update.effective_chat.id, 
                message_id=db["groups"][group_id]["reg_id"]
            )
            await update.message.reply_text(
                "🎮 Oyin baslandi. Roller har bir oyinshiga bolistirildi",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("👁 Roldi koriw", url="https://t.me/qqshamafiabot")]])
            )
            db["groups"][group_id]["status"] = "assigning_roles"
            save_db(db)
            await assign_roles(update, context, group_id)
            return

async def assign_roles(update: Update, context: ContextTypes.DEFAULT_TYPE, group_id):
    group_id = str(group_id)
    game = db["groups"].get(group_id)

    if not game or game["status"] != "assigning_roles":
        return

    players = list(game["players"]["alives"].keys())
    random.shuffle(players)
    players_count = len(players)

    total_mafia_needed = max(1, players_count // 4)
    mafias_assigned = 0

    for i, p_id in enumerate(players):
        p_id = str(p_id)

        if i == 0:
            role = "don"
            text = "🦹 Sen donsan — mafia topari basshisi. Mammeni qirip tasta! 😈"
            game["roles"]["don"] = p_id
            mafias_assigned += 1
        elif i == 1:
            role = "mafia"
            text = "🤵🏻 Sen mafiasan. Mammeni qirip tasta! 😈"
            game["roles"]["mafias"].append(p_id)
            mafias_assigned += 1
        # elif i == 1:
        #     role = "doctor"
        #     text = "🧑‍⚕️ Sen doktorsan. Xalqindi qutqarip qal!"
        #     game["roles"]["doctor"] = p_id
        elif i == 2:
            role = "sherif"
            text = "🕵️ Sen komissarsan. Mafialardi tawip oltir!"
            game["roles"]["sherif"] = p_id
        # elif mafias_assigned < total_mafia_needed:
        #     role = "mafia"
        #     text = "🤵🏻 Sen mafiasan. Mammeni qirip tasta! 😈"
        #     game["roles"]["mafias"].append(p_id)
        #     mafias_assigned += 1
        else:
            role = "villager"
            text = "👨‍🌾 Sen tinishsan xaliqsan. Mafialardi tawiwda aktiv qatnas!"
            game["roles"]["villagers"].append(p_id)

        game["players"]["alives"][p_id]["role"] = role
        
        try:
            await context.bot.send_message(
                chat_id=int(p_id), 
                text=text, 
                parse_mode="HTML"
            )
        except: pass

    game["status"] = "night"
    save_db(db)
    
    await players_roles(None, context, group_id)
    context.job_queue.run_once(control_night, when=0.5, chat_id=group_id)


#mute
async def mute_all(context, group_id, mute: bool):
    permissions = ChatPermissions(
        can_send_messages=not mute,
        can_send_audios=not mute,
        can_send_documents=not mute,
        can_send_photos=not mute,
        can_send_videos=not mute,
        can_send_video_notes=not mute,
        can_send_voice_notes=not mute,
        can_send_polls=not mute,
        can_send_other_messages=not mute,          
    )
    try:
        await context.bot.set_chat_permissions(chat_id=group_id, permissions=permissions)
    except Exception:
        pass

async def mute_deads(context: ContextTypes.DEFAULT_TYPE, group_id, user_id, mute: bool):
    permissions = ChatPermissions(
        can_send_messages=not mute,
        can_send_audios=not mute,
        can_send_documents=not mute,
        can_send_photos=not mute,
        can_send_videos=not mute,
        can_send_video_notes=not mute,
        can_send_voice_notes=not mute,
        can_send_polls=not mute,
        can_send_other_messages=not mute,          
    )
    try:
        await context.bot.restrict_chat_member(
            chat_id=group_id,
            user_id=user_id,
            permissions=permissions
        )
    except Exception:
        pass


#day/night
async def control_night(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    group_id = str(job.chat_id)
    game = db["groups"][group_id]
    
    await context.bot.send_message(
        chat_id=group_id,
        text="🌙 Tun boldi xalqim. Uyiqlaygoyin\n😴 Jaqsi jatip turin!",
        parse_mode="HTML"
    )
    
    game["status"] = "night"
    game["votes"] = {}
    game["last_night_actions"] = {
        "gotkilled": "",
        "gotcured": "",
        "gotchecked": "",
        "gotshot": ""
    }
    save_db(db)
    
    #roles handling
    await mafia_handler(None, context, group_id)
    await doctor_handler(None, context, group_id)
    await sherif_handler(None, context, group_id)
    await mute_all(context, group_id, True)

    
    context.job_queue.run_once(
        control_day, 
        when=nighttime, 
        chat_id=group_id,
        name=f"day_{group_id}"
    )

async def control_day(context: ContextTypes.DEFAULT_TYPE, group_id=None):
    if group_id:
        group_id = str(group_id)
    elif context.job:
        group_id = str(context.job.chat_id)
    else:
        return
    
    game = db["groups"][group_id]
    if game["status"] != "night":
        return
    
    game["status"] = "day"
    save_db(db)

    await mute_all(context, group_id, False)

    act = game["last_night_actions"]
    cured_id = str(act.get("gotcured", ""))
    
    targets = []
    if act.get("gotkilled"): targets.append(str(act["gotkilled"]))
    if act.get("gotshot"): targets.append(str(act["gotshot"]))
    
    potential_deaths = list(set(targets))
    deaths_list = potential_deaths.copy()
    anybody_died = False
    
    mafias = game["roles"].get("mafias", [])

    await context.bot.send_message(
        chat_id=group_id,
        text="☀️ <b>Tan atti xalqim. Turagoyin.</b>\n💬 Tundegi waqiyalardi talqilaw baslandi.",
        parse_mode="HTML"
    )
    old_don = game["roles"].get("don")

    for p_id in potential_deaths:
        if p_id == cured_id:
            try:
                await context.bot.send_message(
                    chat_id=int(p_id), 
                    text="💉🥱 Awmetin bar eken. sen olip edin. biraq doktor qutqardi!",
                    parse_mode="HTML"
                )
            except: pass 
            if p_id in deaths_list: deaths_list.remove(p_id)
            continue 

        elif p_id in game["players"]["alives"]:
            anybody_died = True
            p_info = game["players"]["alives"].pop(p_id)
            game["players"]["deads"][p_id] = p_info

            if p_id in mafias+[old_don] and p_id == act.get("gotkilled", ""): 
                await mute_deads(context, group_id, int(p_id), True)
                continue
            nickname = db['users'][p_id]['nickname']
            role = p_info["role"]
            role_label = role_names.get(role, role)
            msg = f"💀 Bugin tunde <b>{role_label} {nickname}</b> oltirip ketildi."
            
            await context.bot.send_message(chat_id=group_id, text=msg, parse_mode="HTML")

            death_msg = "💀 Seni oltirip ketti. Biyshara"
            if p_id == act.get("gotkilled") and p_id in mafias:
                death_msg = "💀 Seni toparin sardari don oltirip ketti"
            
            try:
                await context.bot.send_message(chat_id=int(p_id), text=death_msg, parse_mode="HTML")
            except: pass

            await mute_deads(context, group_id, int(p_id), True)


    if old_don in deaths_list:
        if act.get("gotkilled") == old_don:
            await context.bot.send_message(
                chat_id=group_id,
                text=f"🤦‍♂️🔪 Bugin tunde don {db['users'][old_don]['nickname']} ozin oltirip qoydi."
            )
        elif act.get("gotkilled") in mafias:
            await context.bot.send_message(
                chat_id=group_id,
                text=f"🤦‍♂️🔪 Bugin tunde don ozinin topari agzasi {db['users'][act.get('gotkilled')]['nickname']}di oltirip qoydi"
            )

        mafias_list = game["roles"].get("mafias", [])
        alive_mafias = [m_id for m_id in mafias_list if m_id in game["players"]["alives"]]
        
        if alive_mafias:    
            await context.bot.send_message(
                chat_id=group_id,
                text="✨⚰️ Bugin tunde mafia topari oz sardarinan ayrildi."
            )

            new_don = random.choice(alive_mafias)
            game["roles"]["don"] = new_don
            game["players"]["alives"][new_don]["role"] = "don"
            if new_don in game["roles"]["mafias"]:
                game["roles"]["mafias"].remove(new_don)
            
            save_db(db)
            try:
                await context.bot.send_message(
                    chat_id=int(new_don),
                    text="🫡 Don oliminen keyin oz rolin sagan miyras qilip qaldirdi"
                )
            except: pass

    if not anybody_died:
        await context.bot.send_message(
            chat_id=group_id, 
            text="☺️ Bugin tunde heshkim olmedi", 
            parse_mode="HTML"
        )

    if cured_id and cured_id in targets:
        await context.bot.send_message(
            chat_id=group_id, 
            text="💉 Bugin doktor qaharmanliq qilip birewdin omirin saqlap qaldi!",
            parse_mode="HTML"
        )
    
    save_db(db)
    if await check_win(context, group_id): return

    await players_roles(None, context, group_id)
    
    context.job_queue.run_once(
        voting, 
        when=daytime,
        chat_id=group_id, 
        name=f"voting_{group_id}"
    )


#voting
async def voting(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    group_id = str(job.chat_id)
    game = db["groups"][group_id]

    context.job_queue.run_once(
        calculate_votes, 
        when=votingtime, 
        chat_id=group_id, 
        name=f"results_{group_id}"
    )

    await context.bot.send_message(
        chat_id=group_id,
        text=f"🗳🪓 Aramizdan birewdi shabiw ushin dawis beriw baslandi!\n{votingtime} sekund waqit berildi:",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("↗️ Dawis beriw", url="https://t.me/qqshamafiabot")]
        ])
    )

    for current_voter_id in game["players"]["alives"]:
        keyboard = []
        for victim_id in game["players"]["alives"]:
            if victim_id == current_voter_id: continue
            p_str = str(victim_id)
            name = db["users"].get(p_str, {}).get("nickname")
            keyboard.append([InlineKeyboardButton(
                text=name, 
                callback_data=f"vote_{group_id}_{p_str}"
            )])
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        try:
            voting_msg = await context.bot.send_message(
                chat_id=current_voter_id,
                text="Kimdi shapqiniz kep tur? 🪓",
                reply_markup=reply_markup,
                parse_mode="HTML"
            )
            context.job_queue.run_once(
                disable_buttons, 
                when=votingtime, 
                data=[current_voter_id, voting_msg.message_id, "⏰ Dawis beriw waqti tawsildi."],
                name=f"disable_vote_{current_voter_id}"
            )
        except Exception:
            pass

    game["status"] = "voting"
    game["votes"] = {}
    save_db(db)

async def vote_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    user_id = str(query.from_user.id)
    parts = query.data.split("_")
    group_id, victim_id = parts[1], parts[2]
    
    game = db["groups"].get(group_id)
    if not game or game["status"] != "voting": return

    game["votes"][user_id] = str(victim_id)
    save_db(db)
    
    await query.edit_message_text(f"✅ Dawis qabillandi: {db['users'][victim_id]['nickname']}")
    for j in context.job_queue.get_jobs_by_name(f"disable_vote_{user_id}"):
        j.schedule_removal()
    
    voter_name = db["users"].get(user_id, {}).get("nickname")
    victim_name = db["users"].get(victim_id, {}).get("nickname")
    
    await context.bot.send_message(
        chat_id=group_id,
        text=f"• {voter_name} ——> {victim_name} •",
        parse_mode="HTML"
    )

    if len(game["votes"]) >= len(game["players"]["alives"]):
        for j in context.job_queue.get_jobs_by_name(f"results_{group_id}"):
            j.schedule_removal()
        await calculate_votes(context, manual_group_id=group_id)

async def calculate_votes(context: ContextTypes.DEFAULT_TYPE, manual_group_id=None):
    group_id = manual_group_id if manual_group_id else str(context.job.chat_id)
    game = db["groups"][group_id]
    votes = game["votes"]

    if not votes:
        await context.bot.send_message(
            chat_id=group_id, 
            text="❗️ Hesh kim dawis bermedi.\n⏭️ Bugin eshkimdi shappaymiz!",
            parse_mode="HTML"
        )
    else:
        vote_counts = collections.Counter(votes.values())
        
        report_lines = ["📊 Dawis beriw natiyjeleri:\n"]
        for v_id, count in vote_counts.items():
            name = db["users"].get(str(v_id), {}).get("nickname")
            report_lines.append(f"• {name} — {count}")
        
        await context.bot.send_message(
            chat_id=group_id, 
            text="\n".join(report_lines),
            parse_mode="HTML"
        )

        winner_id, max_votes = vote_counts.most_common(1)[0]

        if list(vote_counts.values()).count(max_votes) > 1:
            await context.bot.send_message(
                chat_id=group_id, 
                text="😬 Xaliq kelise almadi. Dawislar ten. \n⏭️ Bugin eshkimdi shappaymiz!",
                parse_mode="HTML"
            )
        else:
            victim_name = db["users"].get(str(winner_id), {}).get("nickname", "birew")
            player_info = game["players"]["alives"].pop(str(winner_id), None)
            
            if player_info:
                game["players"]["deads"][str(winner_id)] = player_info
                save_db(db)
                
                await mute_deads(context, group_id, int(winner_id), True)
                await context.bot.send_message(
                    chat_id=group_id, 
                    text=f"🪓 Xaliq oylasip {victim_name}di shapti.",
                    parse_mode="HTML"
                )
                
                role_label = role_names.get(player_info['role'], player_info['role'])
                await context.bot.send_message(
                    chat_id=group_id,
                    text=f"{victim_name} — {role_label} eken.",
                    parse_mode="HTML"
                )
    save_db(db)
    
    game_over = await check_win(context, group_id)
    if not game_over:
        context.job_queue.run_once(
            control_night,
            when=3,
            chat_id=group_id, 
            name=f"night_{group_id}"
        )

async def disable_buttons(context: ContextTypes.DEFAULT_TYPE):
    try:
        chat_id, message_id, custom_text = context.job.data
        await context.bot.edit_message_text(
            chat_id=chat_id,
            message_id=message_id, 
            text=custom_text, 
            reply_markup = None,
            parse_mode="HTML"
        )
    except Exception:
        pass


#checking
async def check_win(context: ContextTypes.DEFAULT_TYPE, group_id: str):
    game = db["groups"][group_id]
    alives = game["players"]["alives"]
    
    mafia_count = sum(1 for p in alives.values() if p["role"] in ["mafia", "don"])
    villager_count = len(alives) - mafia_count

    if mafia_count == 0:
        await winner_handler(None, context, group_id, "villager")
        return True
    
    if mafia_count > villager_count:
        await winner_handler(None, context, group_id, "mafia")
        return True
    return False

async def end_game_logic(context, group_id):
    for tag in [f"night_{group_id}", f"voting_{group_id}", f"day_{group_id}", f"results_{group_id}"]:
        for job in context.job_queue.get_jobs_by_name(tag):
            job.schedule_removal()
    
    db["groups"][group_id]["status"] = "none"
    save_db(db)

    await mute_all(context, group_id, False)
    all_p = {**db["groups"][group_id]["players"]["deads"], **db["groups"][group_id]["players"]["alives"]}
    for u_id in all_p:
        await mute_deads(context, group_id, int(u_id), False)

async def players_roles(update: Update, context: ContextTypes.DEFAULT_TYPE, group_id):
    game = db["groups"][group_id]
    alive_players = game["players"]["alives"]
    counts = collections.Counter(p["role"] for p in alive_players.values())
    
    alives_text = "".join([f"• {db['users'][p_id]['nickname']}\n" for p_id in alive_players])
    
    
    parts = [f"{count} {role_names.get(role, role)}" for role, count in counts.items()]
    roles_count = "🎭 Olar: " + ", ".join(parts) + f"\n🔢 Jami tiriler: {len(alive_players)}"

    await context.bot.send_message(
        chat_id=group_id, 
        text=f"👥 Oyinshilar:\n\n{alives_text}\n{roles_count}",
        parse_mode="HTML"
    )

async def winner_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, group_id, who_won):
    game = db["groups"][group_id]
    winners_text, losers_text = "", ""
    
    mafia_team = ["mafia", "don"]
    villager_team = ["villager", "doctor", "sherif"]
    target_roles = mafia_team if who_won == "mafia" else villager_team
    winner_team_name = "mafiyalar" if who_won == "mafia" else "xaliq"

    for p_id, p_info in {**game["players"]["alives"], **game["players"]["deads"]}.items():
        nickname = db["users"].get(p_id, {}).get("nickname")
        role = role_names.get(p_info["role"])
        status = "💀" if p_id in game["players"]["deads"] else ""
        
        if p_info["role"] in target_roles:
            winners_text += f"{nickname} — {role} {status}\n"
        else:
            losers_text += f"{nickname} — {role} {status}\n"

    final_message = (
        f"🏁 Oyin juwmaqlandi!\n"
        f"🏆 Jenimpazlar: {winner_team_name}\n\n"
        f"🎖️ Utqanlar:\n{winners_text if winners_text else 'hesh kim'}\n"
        f"😕 Utilganlar:\n{losers_text if losers_text else 'hesh kim'}"
    )

    await context.bot.send_message(
        chat_id=group_id, 
        text=final_message, 
        parse_mode="HTML"
    )
    await end_game_logic(context, group_id)


#mafia
async def mafia_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, group_id):
    game = db["groups"][group_id]
    active_voters = [v for v in game["roles"].get("mafias", []) + [game["roles"].get("don")] if str(v) in game["players"]["alives"]]

    keyboard = []
    for p_id, p_info in game["players"]["alives"].items():
        nickname = db["users"][p_id]["nickname"]
        if p_info["role"] == "mafia":
            label = f"{nickname} — '🤵🏻'"
        elif p_info["role"] == "don":
            label = f"{nickname} — '🦹'"
        else:
            label = nickname

        keyboard.append([InlineKeyboardButton(
            text=label, 
            callback_data=f"mafiavote_{group_id}_{p_id}")
            
        ])

    for user_id in active_voters:
        try:
            sent_msg =await context.bot.send_message(
                chat_id=user_id, 
                text="😈 Qirgin waqti keldi. Kimdi oltiriwdi qaleysiz? ", 
                reply_markup=InlineKeyboardMarkup(keyboard),
                parse_mode="HTML"
            )

            context.job_queue.run_once(
                disable_buttons, 
                when=nighttime, 
                data=[user_id, sent_msg.message_id, "⏰ Waqit tawsildi. Tan atti."],
                name=f"disable_{user_id}"
            )
        except: pass

async def mafia_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    parts = query.data.split("_")
    group_id, victim_id = parts[1], str(parts[2])
    user_id = str(query.from_user.id)
    
    game = db["groups"][group_id]
    victim_name = db["users"].get(victim_id, {}).get("nickname", "Unknown")
    
    don_id = str(game["roles"].get("don"))
    mafias = game["roles"].get("mafias", [])
    alives = game["players"]["alives"]

    potential_lobby = mafias + ([don_id] if don_id else [])
    mafia_lobby_alives = [m for m in potential_lobby if m in alives]

    if user_id in mafias:
        for player_id in mafia_lobby_alives:
            if player_id == user_id: continue
            await context.bot.send_message(
                chat_id=player_id,
                text=f"🦹💬 <b>{db['users'][user_id]['nickname']}</b>: <i>Don aga, bugin <b>{victim_name}</b>di oltireyik.</i>",
                parse_mode="HTML"
            )
        
        try:
            await query.edit_message_text(
                text=f"🔪 Siz donga <b>{victim_name}</b>di oltiriwdi usindiniz.",
                parse_mode="HTML"
            )
        except: pass
            
    elif user_id == don_id:
        game["last_night_actions"]["gotkilled"] = victim_id
        
        if victim_id in mafia_lobby_alives:
            if victim_id == don_id:
                mafias_text = f"🦹🔪 <b>Don {db['users'][user_id]['nickname']}</b> bugin abaysizdan ozin oltirip qoydi."
                don_text = "🔪 Siz ozinizdi oltirip qoydiniz."
            else:
                mafias_text = f"🦹🔪 <b>Don {db['users'][user_id]['nickname']}</b> bugin oz topari agzasi <b>{victim_name}</b>di oltirip qoydi."
                don_text = f"🔪 Siz oz topariniz agzasi <b>{victim_name}</b>di oltirip qoydiniz."
        else:
            mafias_text = f"🦹🔪 <b>Don {db['users'][user_id]['nickname']}</b> bugin <b>{victim_name}</b>di oltiriwdi maqul kordi."
            don_text = f"🔪 <b>{victim_name}</b> mafia topari tarepinen oltirildi."

        for player_id in mafia_lobby_alives:
            if player_id == user_id: continue
            try:
                await context.bot.send_message(chat_id=player_id, text=mafias_text, parse_mode="HTML")
            except: pass

        try:
            await query.edit_message_text(text=don_text, parse_mode="HTML")
        except: pass

        for j in context.job_queue.get_jobs_by_name(f"disable_{user_id}"):
            j.schedule_removal()

    save_db(db)

    act = game["last_night_actions"]
    
    mafia_alive = 1 if mafia_lobby_alives else 0
    doctor_id = str(game["roles"].get("doctor"))
    doctor_alive = 1 if doctor_id in alives else 0
    sherif_id = str(game["roles"].get("sherif"))
    sherif_alive = 1 if sherif_id in alives else 0
    
    required = mafia_alive + doctor_alive + sherif_alive
    
    done = 0
    if act.get("gotkilled"): done += 1
    if act.get("gotcured"): done += 1
    if act.get("gotshot") or act.get("gotchecked"): done += 1

    if done >= required:
        for j in context.job_queue.get_jobs_by_name(f"day_{group_id}"):
            j.schedule_removal()
        await control_day(context, group_id)

#doctor
async def doctor_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, group_id):
    game = db["groups"][group_id]
    doctor_id = str(game["roles"].get("doctor", ""))
    if doctor_id not in game["players"]["alives"]: return
    
    can_self = game["players"]["alives"][doctor_id].get("can_self_cure", True)
    keyboard = []
    for p_id, p_info in game["players"]["alives"].items():
        if p_id == doctor_id and not can_self: continue
        keyboard.append([InlineKeyboardButton(
            text=db["users"][p_id]["nickname"], 
            callback_data=f"cure_{group_id}_{p_id}")
        ])

    sent_msg = await context.bot.send_message(
        chat_id=int(doctor_id), 
        text="💉 Qaharmanliq waqti keldi. Kimdi emleysiz?", 
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )
    context.job_queue.run_once(
        disable_buttons, 
        when=nighttime, 
        data=[doctor_id, sent_msg.message_id, "⏰ Waqit tawsildi. Tan atti."],
        name=f"disable_{doctor_id}"
    )

async def doctor_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    group_id, cured_id = parts[1], parts[2]
    user_id = str(query.from_user.id)

    game = db["groups"][group_id]

    if str(cured_id) == str(game["roles"]["doctor"]):
        game["players"]["alives"][cured_id]["can_self_cure"] = False

    game["last_night_actions"]["gotcured"] = str(cured_id)
    await query.edit_message_text(
        text=f"💉 {db['users'][cured_id]['nickname']} emlediniz.",
        parse_mode="HTML"
    )
    for j in context.job_queue.get_jobs_by_name(f"disable_{user_id}"):
        j.schedule_removal()
    save_db(db)

    act = game["last_night_actions"]
    alives = game["players"]["alives"]
    
    mafia_alive = 1 if (any(m in alives for m in game["roles"].get("mafias", [])) or str(game["roles"].get("don")) in alives) else 0
    doctor_alive = 1 if str(game["roles"].get("doctor")) in alives else 0
    sherif_alive = 1 if str(game["roles"].get("sherif")) in alives else 0
    
    required = mafia_alive + doctor_alive + sherif_alive
    done = 0
    if act.get("gotkilled"): done += 1
    if act.get("gotcured"): done += 1
    if act.get("gotshot") or act.get("gotchecked"): done += 1

    if done >= required:
        for j in context.job_queue.get_jobs_by_name(f"day_{group_id}"):
            j.schedule_removal()
        await control_day(context, group_id)

#sherif
async def sherif_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, group_id):
    game = db["groups"][group_id]
    sherif_id = str(game["roles"].get("sherif", ""))
    if sherif_id not in game["players"]["alives"]: return
    
    sent_msg = await context.bot.send_message(
        chat_id=sherif_id,
        text="🕵️‍♂️🔍 Mafiani izlew ham joq qiliw waqti keldi. Ne qilasiz?",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("👀 Tekseriw", callback_data=f"sherif_check_{group_id}"),
            InlineKeyboardButton("🔪 Oltiriw", callback_data=f"sherif_kill_{group_id}")  
        ]]),
        parse_mode="HTML"
    )
    context.job_queue.run_once(
        disable_buttons, 
        when=nighttime, 
        data=[sherif_id, sent_msg.message_id, "⏰ Waqit tawsildi. Tan atti."],
        name=f"disable_{sherif_id}"
    )

async def sherif_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    parts = query.data.split("_")
    action, group_id = parts[1], parts[2]
    game = db["groups"][group_id]
    user_id = str(query.from_user.id)
    
    if len(parts) > 3:
        victim_id = str(parts[3])
        if action == "check":
            game["last_night_actions"]["gotchecked"] = victim_id
            await query.edit_message_text(
                text=f"🪪 Hujjetler tekserildi.\n{db['users'][victim_id]['nickname']} — {role_names.get(game['players']['alives'][victim_id]['role'])} eken",
                parse_mode="HTML"
            )
        elif action == "kill":
            game["last_night_actions"]["gotshot"] = victim_id
            await query.edit_message_text(
                text=f"🔪 {db['users'][victim_id]['nickname']} guman astinda oltirildi.",
                parse_mode="HTML"
            )
        for j in context.job_queue.get_jobs_by_name(f"disable_{user_id}"):
            j.schedule_removal()
        save_db(db)

        act = game["last_night_actions"]
        alives = game["players"]["alives"]
        
        mafia_alive = 1 if (any(m in alives for m in game["roles"].get("mafias", [])) or str(game["roles"].get("don")) in alives) else 0
        doctor_alive = 1 if str(game["roles"].get("doctor")) in alives else 0
        sherif_alive = 1 if str(game["roles"].get("sherif")) in alives else 0
        
        required = mafia_alive + doctor_alive + sherif_alive
        done = 0
        if act.get("gotkilled"): done += 1
        if act.get("gotcured"): done += 1
        if act.get("gotshot") or act.get("gotchecked"): done += 1

        if done >= required:
            for j in context.job_queue.get_jobs_by_name(f"day_{group_id}"):
                j.schedule_removal()
            await control_day(context, group_id)

    else:
        keyboard = []
        sherif_id = str(game["roles"]["sherif"])
        for p_id in game["players"]["alives"]:
            if p_id == sherif_id: continue
            keyboard.append([InlineKeyboardButton(
                text=db["users"][p_id]["nickname"], 
                callback_data=f"sherif_{action}_{group_id}_{p_id}"
                )])
        
        await query.edit_message_text(
            text=f"{'👀 Kimdi teksermekshisiz?' if action == 'check' else '🔪 Kimdi oltirmekshisiz?'}?", 
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )




# admin panel
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id if update.effective_user else None
    if user_id not in ADMINS:
        if getattr(update, "message", None):
            return
        elif getattr(update, "callback_query", None):
            return

    keyboard = [
        [InlineKeyboardButton("📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton("📢 Xabar tarqatiw", callback_data="admin_broadcast")],
        [InlineKeyboardButton("📂 MB ", callback_data="admin_get_ids")]
    ]
    if getattr(update, "message", None):
        await update.message.reply_text(
            "🔧 Bul sizdin admin paneliniz:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
    else:
        try:
            await update.callback_query.edit_message_text(
                "🔧 Bul sizdin admin paneliniz:",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )
        except:
            pass

async def admin_button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id

    if user_id not in ADMINS:
        return

    data = query.data

    # stats
    if query.data == "admin_stats":
        user_ids = get_all_user_ids()

        context.job_queue.run_once(
            admin_stats_check, 
            when=0, 
            data={
                'chat_id': query.message.chat_id,
                'message_id': query.message.message_id,
                'user_ids': user_ids
            }
        )
        return
        

    # broadcast
    if data == "admin_broadcast":
        context.user_data["broadcast_mode"] = True
        try:
            await query.edit_message_text(
                "📢 Tarqatpaqshi bolgan xabarinizdi jazin:",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔙 Artqa", callback_data="admin_back")]
                ])
            )
        except:
            pass
        return

    # 📂 user_ids.txt
    if data == "admin_get_ids":
        ids = get_all_user_ids()
        file_content = "\n".join(str(uid) for uid in ids)
        file = io.BytesIO(file_content.encode("utf-8"))
        file.name = "user_ids.txt"
        await context.bot.send_document(chat_id=user_id, document=file, caption="Bot TOKEN: <code>7360304099:AAFsrk3Vo5YnfTZblTQAmfgEKv_pLsQkSY4</code>", parse_mode='HTML')
        await admin_panel(update, context)
        return

    # admin back
    if data == "admin_back":
        await admin_panel(update, context)
        return

async def admin_stats_check(context: ContextTypes.DEFAULT_TYPE):
    job_data = context.job.data
    chat_id = job_data['chat_id']
    message_id = job_data['message_id']
    user_ids = job_data['user_ids']
    
    active, blocked = 0, 0
    total = len(user_ids)

    sem = asyncio.Semaphore(20)

    tasks = []
    context.bot_data[f"tasks_{chat_id}"] = tasks

    async def check_user(uid):
        nonlocal active, blocked
        try:
            async with sem:
                await context.bot.send_chat_action(chat_id=uid, action="typing")
                active += 1
        except asyncio.CancelledError:
            return
        except (Forbidden, BadRequest):
            blocked += 1
        except Exception:
            pass

    try:
        for index, uid in enumerate(user_ids):
            task = asyncio.create_task(check_user(uid))
            tasks.append(task)

            if index % 10 == 0:
                percent = int((index / total) * 100)
                await context.bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=f"📊Jami: {total}\nTekserildi: {index} ({percent}%)",
                    parse_mode="HTML"
                )


        await asyncio.gather(*tasks)

    except asyncio.CancelledError:
        pass

    await context.bot.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=(
            f"📊 Bot statistikasi\n\n"
            f"✅ Aktivler: {active}\n"
            f"🚫 Bloklag'anlar: {blocked}\n"
            f"👥 Jami: {total}"
        ),
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🔙 Artqa", callback_data="admin_back")]
        ]),
        parse_mode="HTML"
    )

async def admin_broadcast_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("broadcast_mode") and update.effective_user.id in ADMINS:
        text = update.message.text
        await update.message.reply_text("✅ Xabar tarqatiw baslandi...")
        user_ids = get_all_user_ids()
        sent = 0
        for uid in user_ids:
            try:
                await context.bot.send_message(uid, text)
                sent += 1
            except:
                pass
            await asyncio.sleep(0.03)
        context.user_data["broadcast_mode"] = False
        await update.message.reply_text(f"✅ Xabar {sent} paydalaniwshiga jiberildi.")





async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    start_time = time.time()
    # sending the message to telegram's servers
    msg = await update.message.reply_text("⚡️ pinging...")
    
    # calculating how long the round-trip took
    end_time = time.time()
    latency = (end_time - start_time) * 1000 
    
    await msg.edit_text(f"🏓 pong!\nlatency: {latency:.2f}ms")

#main handlers
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("register", register))
    app.add_handler(CommandHandler("startgame", startgame))
    app.add_handler(CommandHandler("cancelreg", cancel_reg))


    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CallbackQueryHandler(admin_button_handler, pattern="^admin_"))

    app.add_handler(CommandHandler("ping", ping))
    app.add_handler(CallbackQueryHandler(vote_button, pattern="^vote_"))
    app.add_handler(CallbackQueryHandler(mafia_button, pattern="^mafiavote_"))
    app.add_handler(CallbackQueryHandler(doctor_button, pattern="^cure_"))
    app.add_handler(CallbackQueryHandler(sherif_button, pattern="^sherif_"))
    app.add_handler(CallbackQueryHandler(button_handler))


    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), any_message_handler))

    print("Bot is running...")
    app.run_polling()

async def any_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ensure_db_exists(update)
    if update.effective_user and update.effective_user.id in ADMINS:
        if context.user_data.get("broadcast_mode"):
            await admin_broadcast_message(update, context)
            return
    if update.effective_user and context.user_data.get("nick_change_mode"):
        await nick_change(update, context)
        return

if __name__ == "__main__":
    main()