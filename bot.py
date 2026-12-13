import os
import json
import time
import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Optional, Dict, Any

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MessageEntity,
)
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Ensure DATA_DIR is consistent before importing core
os.environ.setdefault("DATA_DIR", os.environ.get("DATA_DIR", os.path.dirname(os.path.abspath(__file__))))
import main as core
import br_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
log = logging.getLogger("denial-glory-bot")

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_IDS = {int(x.strip()) for x in os.environ.get("ADMIN_IDS", "").replace(";", ",").split(",") if x.strip().isdigit()}
DATA_DIR = os.environ.get("DATA_DIR") or getattr(core, "DATA_DIR", os.path.dirname(os.path.abspath(__file__)))
os.makedirs(DATA_DIR, exist_ok=True)
USERS_DB_FILE = os.path.join(DATA_DIR, "bot_users.json")

BOT_NAME = os.environ.get("BOT_NAME", getattr(core, "BOT_NAME", "Denial Glory Bot"))

# Telegram premium custom emoji IDs (provided by user)
E = {
    "love": "5192725652544984736",       # 😍
    "ugh": "5195039832463670583",        # 😖
    "grin": "5193134765359792552",       # 😁
    "star": "5253918486857543786",       # 🤩
    "slight": "5260531529607575797",     # 🙂
    "neutral": "5258449170548684435",    # 😑
    "middle": "5262786400322876063",     # 🖕
    "dizzyspiral": "5262867545139999588",# 😵‍💫
    "dizzy": "5287666063536844771",      # 😵
    "hearts": "5291981195704298847",     # 🥰
    "kiss": "5298825715716747748",       # 😗
    "smiletear": "5310123433915345766",  # 🥲
    "sweat": "5312072571678652074",      # 😓
    "devil": "5317016822065688459",      # 😈
    "unamused": "5328279493331151552",   # 😒
    "wink": "5327834556194128138",       # 😉
    "eye": "5330306571865980242",        # 👁️
    "thumbup": "5330020518454132157",    # 👍
    "trash": "5330161393381441944",      # 🗑️
    "angel": "5332476823135614911",      # 😇
    "rofl": "5332356881878906867",       # 🤣
    "plead": "5337139547006331160",      # 🥺
    "hushed": "5334913993737794454",     # 😯
    "cool": "5334961504666023602",       # 😎
    "atom": "5339031978316429379",       # ⚛️
    "alarm": "5339483044371787678",      # ⏰
    "rage": "5343802999787515670",       # 🤬
    "ghost": "5341392556766818991",      # 👻
    "ok": "5345857527458329224",         # 👌
    "triumph": "5346164308382348627",   # 😤
    "tongue": "5348352199082668965",     # 😜
    "cry": "5352920141615101660",        # 😭
    "melt": "5352899152109926106",       # 🫠
    "yinyang": "5350453885494393055",    # ☯️
    "heartbreak": "5352817839789079481", # 💔
    "record": "5352850863792616985",     # ⏺️
    "sleep": "5350384882549815888",      # 😴
    "skull": "5353013947995814312",      # ☠️
    "think": "5359601285366577080",      # 🤔
    "flushed": "5368729250511743989",    # 😳
    "thumbdown": "5368847014220033456",  # 👎
    "heartbreak2": "5372802773588932320",# 💔
    "mask": "5373301389227226013",       # 😷
    "shush": "5375219650470638234",      # 🤫
    "scream": "5377681491364968840",     # 😱
    "dizzy2": "5379828618530682628",    # 😵‍💫
    "zipper": "5380009178955807713",     # 🤐
    "slight2": "5415974908674995366",    # 🙂
    "bulb": "5416074916988484561",       # 💡
    "money": "5427323152868866481",      # 🤑
    "angry": "5427178223492429554",      # 😠
    "clown": "5438635697294571730",      # 🤡
    "flushed2": "5436295988090273656",   # 😳
    "smiletear2": "5438144503359767283", # 🥲
    "squint": "5438494624798772655",     # 😝
    "villain": "5438459951527787281",    # 🦹
    "fire": "5442635527322889727",       # 🔥
    "vulcan": "5443069336199657961",     # 🖖
    "flower": "5442782775981669831",     # 🌸
    "reload": "5443155269905316359",     # 🔄
    "ff": "5442952581808680731",         # ⏩
    "cross": "5443143274061657346",      # ❌
    "poop": "5442711256186255034",       # 💩
    "rock": "5443005908122627867",       # 👌/🤘
    "alien": "5453913870924018439",      # 👽
    "book": "5461114598344129990",       # 📖
    "clown2": "5465481536407103702",     # 🤡
    "nsfw": "5465541056063898225",       # 🔞
    "heart_hands": "5193169043493781852",# 🫶
    "sick": "5192694608521363917",       # 🤒
}

# fallback visible chars (used as the anchor char inside <tg-emoji>)
E_CHAR = {
    "love":"😍","ugh":"😖","grin":"😁","star":"🤩","slight":"🙂","neutral":"😑","middle":"🖕",
    "dizzyspiral":"😵","dizzy":"😵","hearts":"🥰","kiss":"😗","smiletear":"🥲","sweat":"😓",
    "devil":"😈","unamused":"😒","wink":"😉","eye":"👁","thumbup":"👍","trash":"🗑","angel":"😇",
    "rofl":"🤣","plead":"🥺","hushed":"😯","cool":"😎","atom":"⚛","alarm":"⏰","rage":"🤬",
    "ghost":"👻","ok":"👌","triumph":"😤","tongue":"😜","cry":"😭","melt":"🫠","yinyang":"☯",
    "heartbreak":"💔","record":"⏺","sleep":"😴","skull":"☠","think":"🤔","flushed":"😳",
    "thumbdown":"👎","heartbreak2":"💔","mask":"😷","shush":"🤫","scream":"😱","dizzy2":"😵",
    "zipper":"🤐","slight2":"🙂","bulb":"💡","money":"🤑","angry":"😠","clown":"🤡",
    "flushed2":"😳","smiletear2":"🥲","squint":"😝","villain":"🦹","fire":"🔥","vulcan":"🖖",
    "flower":"🌸","reload":"🔄","ff":"⏩","cross":"❌","poop":"💩","rock":"🤘","alien":"👽",
    "book":"📖","clown2":"🤡","nsfw":"🔞","heart_hands":"🫶","sick":"🤒",
}

def em(name: str) -> str:
    """Return a premium custom emoji HTML tag."""
    eid = E.get(name)
    ch = E_CHAR.get(name, "•")
    if not eid:
        return ch
    return f'<tg-emoji emoji-id="{eid}">{ch}</tg-emoji>'

def ems(*names: str) -> str:
    return "".join(em(n) for n in names)

# ----------------- storage -----------------

def _load_db() -> Dict[str, Any]:
    if not os.path.exists(USERS_DB_FILE):
        return {"users": {}}
    try:
        with open(USERS_DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"users": {}}

def _save_db(db: Dict[str, Any]):
    tmp = USERS_DB_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)
    os.replace(tmp, USERS_DB_FILE)

def get_user_record(tg_id: int, username: str = "", first_name: str = "") -> Dict[str, Any]:
    db = _load_db()
    users = db.setdefault("users", {})
    key = str(tg_id)
    now = time.time()
    rec = users.get(key)
    if not rec:
        rec = {
            "tg_id": tg_id,
            "username": username or "",
            "first_name": first_name or "",
            "first_seen": now,
            "last_seen": now,
            "approved_until": 0,
            "banned": False,
            "ban_reason": "",
            "approved_by": None,
            "notes": "",
        }
        users[key] = rec
        _save_db(db)
        log.info("New user registered: %s (%s)", tg_id, username)
    else:
        # update seen/name
        rec["last_seen"] = now
        if username:
            rec["username"] = username
        if first_name:
            rec["first_name"] = first_name
        users[key] = rec
        _save_db(db)
    return rec

def set_user_record(tg_id: int, **patch) -> Dict[str, Any]:
    db = _load_db()
    users = db.setdefault("users", {})
    key = str(tg_id)
    rec = users.get(key) or {"tg_id": tg_id, "first_seen": time.time()}
    rec.update(patch)
    rec["last_seen"] = time.time()
    users[key] = rec
    _save_db(db)
    return rec

def all_users() -> list:
    db = _load_db()
    return list(db.get("users", {}).values())

def is_admin(tg_id: int) -> bool:
    return tg_id in ADMIN_IDS

def is_banned(tg_id: int) -> bool:
    rec = _load_db().get("users", {}).get(str(tg_id), {})
    return bool(rec.get("banned"))

def is_approved(tg_id: int) -> bool:
    if is_admin(tg_id):
        return True
    rec = _load_db().get("users", {}).get(str(tg_id), {})
    if rec.get("banned"):
        return False
    until = float(rec.get("approved_until", 0) or 0)
    return until > time.time()

def approval_left(tg_id: int) -> int:
    rec = _load_db().get("users", {}).get(str(tg_id), {})
    return max(0, int(float(rec.get("approved_until", 0) or 0) - time.time()))

def fmt_duration(seconds: int) -> str:
    s = int(max(0, seconds))
    d, rem = divmod(s, 86400)
    h, rem = divmod(rem, 3600)
    m, sec = divmod(rem, 60)
    parts = []
    if d: parts.append(f"{d}d")
    if h: parts.append(f"{h}h")
    if m: parts.append(f"{m}m")
    if not parts: parts.append(f"{sec}s")
    return " ".join(parts)

def parse_duration(text: str) -> Optional[int]:
    t = text.strip().lower()
    if t in ("perm", "permanent", "forever"):
        return 365 * 24 * 3600 * 10  # 10 years
    m = re.fullmatch(r"(\d+)\s*([smhdw])", t)
    if not m:
        return None
    n = int(m.group(1))
    unit = m.group(2)
    mult = {"s":1, "m":60, "h":3600, "d":86400, "w":604800}[unit]
    return n * mult

# ----------------- UI helpers -----------------

def main_menu(tg_id: int) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("🚀 Start Guild", callback_data="menu:startguild"),
         InlineKeyboardButton("📊 My Status", callback_data="menu:status")],
        [InlineKeyboardButton("👥 My Teams", callback_data="menu:teams"),
         InlineKeyboardButton("🤖 Accounts", callback_data="menu:accounts")],
        [InlineKeyboardButton("⏸ Pause/Resume", callback_data="menu:pause"),
         InlineKeyboardButton("🔄 Restart", callback_data="menu:restart")],
        [InlineKeyboardButton("📜 Logs", callback_data="menu:logs"),
         InlineKeyboardButton("❓ Help", callback_data="menu:help")],
    ]
    if is_admin(tg_id):
        rows.append([InlineKeyboardButton("🛡 Admin Panel", callback_data="menu:admin")])
    return InlineKeyboardMarkup(rows)

def admin_menu() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton("✅ Approve", callback_data="admin:approve_help"),
         InlineKeyboardButton("🚫 Revoke", callback_data="admin:revoke_help")],
        [InlineKeyboardButton("⛔ Ban", callback_data="admin:ban_help"),
         InlineKeyboardButton("🟢 Unban", callback_data="admin:unban_help")],
        [InlineKeyboardButton("📋 Users", callback_data="admin:users"),
         InlineKeyboardButton("📈 All Status", callback_data="admin:allstatus")],
        [InlineKeyboardButton("⬅ Back", callback_data="menu:home")],
    ]
    return InlineKeyboardMarkup(rows)

def back_menu(tg_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅ Back to Menu", callback_data="menu:home")]])

def bot_count_menu() -> InlineKeyboardMarkup:
    # minimum 4, options 4,8,12,16
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("4 bots (default)", callback_data="count:4"),
         InlineKeyboardButton("8 bots", callback_data="count:8")],
        [InlineKeyboardButton("12 bots", callback_data="count:12"),
         InlineKeyboardButton("16 bots", callback_data="count:16")],
        [InlineKeyboardButton("⬅ Cancel", callback_data="menu:home")],
    ])

def region_menu() -> InlineKeyboardMarkup:
    regions = ["BD", "IND", "SG", "ME", "BR", "US", "ID", "TH"]
    rows = []
    row = []
    for r in regions:
        row.append(InlineKeyboardButton(r, callback_data=f"region:{r}"))
        if len(row) == 4:
            rows.append(row); row=[]
    if row: rows.append(row)
    rows.append([InlineKeyboardButton("⬅ Cancel", callback_data="menu:home")])
    return InlineKeyboardMarkup(rows)

async def safe_reply(update: Update, text: str, reply_markup=None):
    # send with HTML parse mode (for premium emoji tags)
    if update.callback_query:
        q = update.callback_query
        try:
            await q.edit_message_text(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup, disable_web_page_preview=True)
        except Exception:
            await q.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup, disable_web_page_preview=True)
    else:
        await update.effective_message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=reply_markup, disable_web_page_preview=True)

async def deny(update: Update, tg_id: int):
    rec = _load_db().get("users", {}).get(str(tg_id), {})
    if rec.get("banned"):
        msg = f"{em('cross')} <b>Access denied.</b>\n\n{em('skull')} Your account is <b>banned</b>.\nReason: <code>{rec.get('ban_reason') or 'No reason'}</code>\n\n{em('bulb')} Contact the admin if you think this is a mistake."
    else:
        msg = (f"{em('cross')} <b>Access denied.</b>\n\n"
               f"{em('shush')} You are not approved to use <b>{BOT_NAME}</b>.\n"
               f"{em('bulb')} Send your ID to the admin for approval.\n\n"
               f"{em('eye')} Your Telegram ID: <code>{tg_id}</code>")
    await safe_reply(update, msg, reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("🆔 My ID", callback_data="menu:myid"), InlineKeyboardButton("❓ Help", callback_data="menu:help")]]))

def user_label(rec: Dict[str, Any]) -> str:
    name = rec.get("first_name") or rec.get("username") or str(rec.get("tg_id"))
    uname = f" (@{rec['username']})" if rec.get("username") else ""
    return f"{name}{uname} [<code>{rec.get('tg_id')}</code>]"

def status_line_for_user(tg_id: int) -> str:
    rec = _load_db().get("users", {}).get(str(tg_id), {})
    if rec.get("banned"):
        return f"{em('skull')} BANNED"
    if is_admin(tg_id):
        return f"{em('cool')} ADMIN"
    until = float(rec.get("approved_until", 0) or 0)
    if until > time.time():
        return f"{em('ok')} APPROVED ({fmt_duration(int(until-time.time()))} left)"
    if until > 0:
        return f"{em('alarm')} EXPIRED"
    return f"{em('hushed')} NOT APPROVED"

# ----------------- guards -----------------

async def ensure_user(update: Update) -> Optional[Dict[str, Any]]:
    u = update.effective_user
    if not u:
        return None
    return get_user_record(u.id, u.username or "", u.first_name or "")

async def require_approved(update: Update) -> bool:
    u = update.effective_user
    if not u:
        return False
    await ensure_user(update)
    if is_banned(u.id) or not is_approved(u.id):
        await deny(update, u.id)
        return False
    return True

async def require_admin(update: Update) -> bool:
    u = update.effective_user
    if not u:
        return False
    await ensure_user(update)
    if not is_admin(u.id):
        await safe_reply(update, f"{em('cross')} <b>Admin only.</b>\n{em('angry')} This action is restricted.", reply_markup=back_menu(u.id))
        return False
    return True

# ----------------- command handlers -----------------

WELCOME = (
    "{fire} <b>{bot}</b> {fire}\n"
    "{star} <i>Premium BR Glory Control Panel</i> {star}\n\n"
    "{vulcan} Welcome, <b>{name}</b>!\n"
    "{eye} Your ID: <code>{tg_id}</code>\n"
    "{atom} Status: {status}\n\n"
    "{bulb} Use the buttons below to control your guild bots.\n"
    "{flower} Default bot count is <b>4</b> (you can pick 4/8/12/16).\n"
)

def welcome_text(u) -> str:
    rec = _load_db().get("users", {}).get(str(u.id), {})
    return WELCOME.format(
        fire=em('fire'), bot=BOT_NAME, star=em('star'), vulcan=em('vulcan'),
        name=(u.first_name or u.username or 'User'),
        eye=em('eye'), tg_id=u.id, atom=em('atom'),
        status=status_line_for_user(u.id),
        bulb=em('bulb'), flower=em('flower'),
    )

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await ensure_user(update)
    if is_banned(u.id) or (not is_approved(u.id)):
        await deny(update, u.id)
        return
    await safe_reply(update, welcome_text(u), reply_markup=main_menu(u.id))

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await ensure_user(update)
    txt = (
        f"{em('book')} <b>{BOT_NAME} — Help</b>\n\n"
        f"{em('fire')} <b>User commands</b>\n"
        f"/start — open menu\n"
        f"/startguild &lt;clan_id&gt; [count] [region] — start bots (count 4/8/12/16)\n"
        f"/status — your/bot status\n"
        f"/teams — list teams\n"
        f"/accounts — list running accounts\n"
        f"/pause &lt;uid|all&gt; — pause\n"
        f"/resume &lt;uid|all&gt; — resume\n"
        f"/logs — recent logs\n"
        f"/myid — show your Telegram ID\n\n"
        f"{em('cool')} <b>Admin commands</b>\n"
        f"/approve &lt;user_id&gt; &lt;duration&gt;  (e.g. 30m, 2h, 7d, perm)\n"
        f"/revoke &lt;user_id&gt;\n"
        f"/ban &lt;user_id&gt; [reason]\n"
        f"/unban &lt;user_id&gt;\n"
        f"/users — list users\n"
        f"/broadcast &lt;message&gt;\n\n"
        f"{em('bulb')} Tip: every new user must be approved by admin (with time)."
    )
    await safe_reply(update, txt, reply_markup=main_menu(u.id))

async def cmd_myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await ensure_user(update)
    await safe_reply(update, f"{em('eye')} Your Telegram ID: <code>{u.id}</code>", reply_markup=back_menu(u.id))

async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await ensure_user(update)
    context.user_data['flow'] = None
    context.user_data['guild'] = {}
    await safe_reply(update, f"{em('ok')} Cancelled.", reply_markup=main_menu(u.id))


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    await send_status(update)

async def send_status(update: Update):
    u = update.effective_user
    st = core.bot_state
    accounts = st.accounts
    online = sum(1 for a in accounts.values() if str(a.get('status','')).upper() in ('ONLINE','IN_MATCH','SEARCHING','IN_TEAM'))
    paused = sum(1 for a in accounts.values() if a.get('is_paused'))
    total = len(accounts)
    matches = int(getattr(st, 'total_matches', 0) or 0)
    exp = int(getattr(st, 'total_exp_gained', 0) or 0)
    creating = bool(getattr(st, 'creating', False))
    glory = 0
    try:
        glory = core._load_glory()
    except Exception:
        pass
    approval = status_line_for_user(u.id)
    left = approval_left(u.id)
    left_txt = fmt_duration(left) if left else ("unlimited" if is_admin(u.id) else "none")
    txt = (
        f"{em('fire')} <b>{BOT_NAME} — Status</b> {em('fire')}\n\n"
        f"{em('atom')} Bot state: {'{0} CREATING...'.format(em('reload')) if creating else '{0} READY'.format(em('ok'))}\n"
        f"{em('alien')} Total accounts: <b>{total}</b>\n"
        f"{em('record')} Online: <b>{online}</b>   {em('sleep')} Paused: <b>{paused}</b>\n"
        f"{em('ff')} Matches: <b>{matches}</b>\n"
        f"{em('star')} Total EXP gained: <b>{exp}</b>\n"
        f"{em('money')} Glory: <b>{glory}</b>\n\n"
        f"{em('cool')} Your access: {approval}\n"
        f"{em('alarm')} Time left: <b>{left_txt}</b>\n"
    )
    await safe_reply(update, txt, reply_markup=main_menu(u.id))

async def cmd_teams(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    await send_teams(update)

async def send_teams(update: Update):
    teams = core.load_all_team_files()
    if not teams:
        await safe_reply(update, f"{em('hushed')} <b>No teams found yet.</b>\n{em('bulb')} Use <b>Start Guild</b> to create bots.", reply_markup=main_menu(update.effective_user.id))
        return
    lines = [f"{em('fire')} <b>{BOT_NAME} — Teams</b> {em('fire')}\n"]
    for t in teams[-15:]:
        gid = t.get('group_id') or t.get('id') or '?'
        clan = t.get('clan_id') or '?'
        region = t.get('region') or '?'
        cnt = len(t.get('accounts', []))
        owner = t.get('owner') or '-'
        lines.append(f"{em('flower')} <b>{gid}</b> | clan: <code>{clan}</code> | region: <b>{region}</b> | bots: <b>{cnt}</b> | owner: <code>{owner}</code>")
    if len(teams) > 15:
        lines.append(f"\n{em('bulb')} Showing last 15 of {len(teams)} teams.")
    await safe_reply(update, "\n".join(lines), reply_markup=main_menu(update.effective_user.id))

async def cmd_accounts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    await send_accounts(update)

async def send_accounts(update: Update):
    accounts = list(core.bot_state.accounts.values())
    if not accounts:
        await safe_reply(update, f"{em('hushed')} <b>No accounts running.</b>", reply_markup=main_menu(update.effective_user.id))
        return
    lines = [f"{em('alien')} <b>Accounts</b> ({len(accounts)})\n"]
    for a in accounts[:25]:
        uid = a.get('uid')
        nick = a.get('nickname') or uid
        status = a.get('status') or 'UNKNOWN'
        paused = a.get('is_paused')
        matches = a.get('matches_played', a.get('matches', 0))
        icon = em('sleep') if paused else (em('record') if status in ('ONLINE','IN_MATCH','SEARCHING') else em('dizzy'))
        lines.append(f"{icon} <code>{uid}</code> | <b>{nick}</b> | {status} | matches:{matches}")
    if len(accounts) > 25:
        lines.append(f"\n{em('bulb')} Showing 25 of {len(accounts)}.")
    await safe_reply(update, "\n".join(lines), reply_markup=main_menu(update.effective_user.id))

# ----------------- start guild flow -----------------

REGIONS = ["BD","IND","SG","ME","BR","US","ID","TH","VN","PK","RU","NA"]

async def cmd_startguild(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    # /startguild <clan_id> [count] [region]
    args = context.args or []
    if len(args) >= 1:
        clan_id = args[0].strip()
        count = int(args[1]) if len(args) > 1 and args[1].isdigit() else 4
        region = args[2].upper().strip() if len(args) > 2 else "BD"
        await start_guild_action(update, context, clan_id, count, region)
        return
    # interactive flow
    context.user_data['flow'] = 'await_clan'
    await safe_reply(update,
        f"{em('fire')} <b>Start Guild Bots</b>\n\n"
        f"{em('book')} Step 1/3: Send the <b>Clan / Guild ID</b> (numbers).\n\n"
        f"{em('bulb')} Example: <code>3101807266</code>\n"
        f"{em('cross')} Send /cancel to abort.",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="menu:home")]]))

async def start_guild_action(update: Update, context: ContextTypes.DEFAULT_TYPE, clan_id: str, count: int, region: str):
    u = update.effective_user
    if not await require_approved(update):
        return
    clan_id = str(clan_id).strip()
    if not clan_id.isdigit():
        await safe_reply(update, f"{em('cross')} Invalid clan ID. Send numbers only.", reply_markup=main_menu(u.id))
        return
    count = core.normalize_bot_count(count)
    region = region.upper().strip() or "BD"
    if region not in REGIONS:
        # allow but warn
        pass
    if core.bot_state.creating:
        await safe_reply(update, f"{em('reload')} <b>Bot creation is already in progress.</b>\n{em('alarm')} Please wait until it finishes.", reply_markup=main_menu(u.id))
        return
    # register user
    await ensure_user(update)

    msg = (
        f"{em('fire')} <b>Starting Guild Bots</b> {em('fire')}\n\n"
        f"{em('eye')} Clan ID: <code>{clan_id}</code>\n"
        f"{em('alien')} Bots: <b>{count}</b> ({count//4} squad(s) of 4)\n"
        f"{em('flower')} Region: <b>{region}</b>\n"
        f"{em('cool')} Owner: <code>{u.id}</code>\n\n"
        f"{em('reload')} Creating accounts and launching workers... this may take a few minutes.\n"
        f"{em('bulb')} I’ll notify you when done."
    )
    await safe_reply(update, msg, reply_markup=main_menu(u.id))

    async def job():
        try:
            accounts = await core.create_four_accounts(region=region, clan_id=clan_id, count=count, owner_username=str(u.id))
            ok = len(accounts) if accounts else 0
            if ok:
                txt = (f"{em('ok')} <b>Guild bots started!</b>\n\n"
                       f"{em('eye')} Clan: <code>{clan_id}</code>\n"
                       f"{em('alien')} Bots created: <b>{ok}/{count}</b>\n"
                       f"{em('flower')} Region: <b>{region}</b>\n"
                       f"{em('fire')} Workers are connecting/matchmaking now.")
            else:
                txt = (f"{em('cross')} <b>Failed to create bots.</b>\n"
                       f"{em('sweat')} Clan: <code>{clan_id}</code>\n"
                       f"{em('bulb')} Try again later (guest generation can fail/rate-limit).")
            await context.bot.send_message(chat_id=u.id, text=txt, parse_mode=ParseMode.HTML, reply_markup=main_menu(u.id), disable_web_page_preview=True)
        except Exception as e:
            log.exception("start_guild job failed")
            try:
                await context.bot.send_message(chat_id=u.id, text=f"{em('cross')} <b>Error:</b> <code>{e}</code>", parse_mode=ParseMode.HTML)
            except Exception:
                pass

    context.application.create_task(job())

# ----------------- pause/resume/restart/logs -----------------

async def cmd_pause(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    args = context.args or []
    if not args:
        await safe_reply(update, f"{em('sleep')} Usage: /pause &lt;uid|all&gt;", reply_markup=main_menu(update.effective_user.id))
        return
    target = args[0].strip()
    if target.lower() == 'all':
        accs = list(core.bot_state.accounts.keys())
        for k in accs:
            core.bot_state.toggle_pause(k, True)
        await safe_reply(update, f"{em('ok')} Paused <b>{len(accs)}</b> accounts.", reply_markup=main_menu(update.effective_user.id))
    else:
        new_state = core.bot_state.toggle_pause(target, True)
        await safe_reply(update, f"{em('ok')} Pause for <code>{target}</code>: <b>{new_state}</b>", reply_markup=main_menu(update.effective_user.id))

async def cmd_resume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    args = context.args or []
    if not args:
        await safe_reply(update, f"{em('record')} Usage: /resume &lt;uid|all&gt;", reply_markup=main_menu(update.effective_user.id))
        return
    target = args[0].strip()
    if target.lower() == 'all':
        accs = list(core.bot_state.accounts.keys())
        for k in accs:
            core.bot_state.toggle_pause(k, False)
        await safe_reply(update, f"{em('ok')} Resumed <b>{len(accs)}</b> accounts.", reply_markup=main_menu(update.effective_user.id))
    else:
        new_state = core.bot_state.toggle_pause(target, False)
        await safe_reply(update, f"{em('ok')} Paused state for <code>{target}</code>: <b>{new_state}</b>", reply_markup=main_menu(update.effective_user.id))

async def cmd_restart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    args = context.args or []
    if not args:
        await safe_reply(update, f"{em('reload')} Usage: /restart &lt;uid&gt;", reply_markup=main_menu(update.effective_user.id))
        return
    uid = args[0].strip()
    # simple restart: cancel worker if exists; engine/account_loop will be relaunched on next manual action only if we have creds
    # try to relaunch from saved team files
    relaunched = await relaunch_account(uid)
    if relaunched:
        await safe_reply(update, f"{em('ok')} Restart requested for <code>{uid}</code>.", reply_markup=main_menu(update.effective_user.id))
    else:
        await safe_reply(update, f"{em('cross')} Could not restart <code>{uid}</code>. (not found in saved teams)", reply_markup=main_menu(update.effective_user.id))

async def relaunch_account(uid: str) -> bool:
    uid = str(uid).strip()
    # cancel existing
    for k in list(core.bot_state.account_workers.keys()):
        if k == uid or core.bot_state.auth_to_game_id.get(k) == uid or core.bot_state.game_to_auth_id.get(k) == uid:
            try:
                core.bot_state.account_workers[k].cancel()
            except Exception:
                pass
            core.bot_state.account_workers.pop(k, None)
    # find in teams
    teams = core.load_all_team_files()
    for t in teams:
        for a in t.get('accounts', []):
            if str(a.get('uid')) == uid or str(a.get('account_id')) == uid:
                auth_uid = str(a.get('uid'))
                pwd = str(a.get('password',''))
                region = str(t.get('region','BD'))
                clan = str(t.get('clan_id',''))
                gid = str(t.get('group_id') or t.get('id') or 'default')
                acc_id = str(a.get('account_id') or auth_uid)
                core.bot_state.register_account(uid=acc_id, nickname=str(a.get('nickname') or f'denial_{auth_uid[-4:]}'), region=region, level=2, exp=48, likes=0, auth_uid=auth_uid, group_id=gid, clan_id=clan)
                core.bot_state.update_status(acc_id, 'CONNECTING', 0)
                task = asyncio.create_task(br_engine.account_loop_guest(auth_uid, pwd, region_override=region, clan_override=clan, group_id=gid))
                core.bot_state.account_workers[auth_uid] = task
                return True
    return False

async def cmd_logs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_approved(update):
        return
    n = 15
    if context.args and context.args[0].isdigit():
        n = max(5, min(40, int(context.args[0])))
    logs = core.bot_state.logs[-n:]
    if not logs:
        await safe_reply(update, f"{em('hushed')} No logs yet.", reply_markup=main_menu(update.effective_user.id))
        return
    lines = [f"{em('book')} <b>Recent logs</b>\n"]
    for item in logs:
        t = item.get('time','')
        msg = str(item.get('msg') or item.get('message') or '')
        msg = msg.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
        if len(msg) > 180:
            msg = msg[:180] + '...'
        lines.append(f"<code>{t}</code> {msg}")
    await safe_reply(update, "\n".join(lines), reply_markup=main_menu(update.effective_user.id))

# ----------------- admin commands -----------------

async def cmd_approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    args = context.args or []
    if len(args) < 2:
        await safe_reply(update, f"{em('bulb')} Usage: /approve &lt;user_id&gt; &lt;duration&gt;\nExample: <code>/approve 123456789 7d</code>\nDurations: 30m, 2h, 7d, 30d, perm", reply_markup=admin_menu())
        return
    if not args[0].isdigit():
        await safe_reply(update, f"{em('cross')} user_id must be numeric.", reply_markup=admin_menu())
        return
    target = int(args[0])
    dur = parse_duration(args[1])
    if not dur:
        await safe_reply(update, f"{em('cross')} Invalid duration. Use 30m / 2h / 7d / 30d / perm", reply_markup=admin_menu())
        return
    until = time.time() + dur
    rec = get_user_record(target)
    set_user_record(target, approved_until=until, approved_by=update.effective_user.id, banned=False, ban_reason='')
    await safe_reply(update, f"{em('ok')} <b>Approved</b> {user_label(get_user_record(target))}\n{em('alarm')} Duration: <b>{fmt_duration(dur)}</b>\n{em('book')} Expires: <code>{datetime.fromtimestamp(until).strftime('%Y-%m-%d %H:%M:%S')}</code>", reply_markup=admin_menu())
    try:
        await context.bot.send_message(chat_id=target, text=f"{em('ok')} <b>You have been approved!</b>\n{em('fire')} Bot: <b>{BOT_NAME}</b>\n{em('alarm')} Duration: <b>{fmt_duration(dur)}</b>\n{em('bulb')} Use /start to open the menu.", parse_mode=ParseMode.HTML)
    except Exception:
        pass

async def cmd_revoke(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    args = context.args or []
    if len(args) < 1 or not args[0].isdigit():
        await safe_reply(update, f"{em('bulb')} Usage: /revoke &lt;user_id&gt;", reply_markup=admin_menu())
        return
    target = int(args[0])
    set_user_record(target, approved_until=0)
    await safe_reply(update, f"{em('ok')} Revoked approval for <code>{target}</code>.", reply_markup=admin_menu())
    try:
        await context.bot.send_message(chat_id=target, text=f"{em('cross')} Your access to <b>{BOT_NAME}</b> was revoked by admin.", parse_mode=ParseMode.HTML)
    except Exception:
        pass

async def cmd_ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    args = context.args or []
    if len(args) < 1 or not args[0].isdigit():
        await safe_reply(update, f"{em('bulb')} Usage: /ban &lt;user_id&gt; [reason]", reply_markup=admin_menu())
        return
    target = int(args[0])
    reason = " ".join(args[1:]).strip() if len(args) > 1 else "No reason"
    set_user_record(target, banned=True, ban_reason=reason, approved_until=0)
    await safe_reply(update, f"{em('skull')} <b>Banned</b> <code>{target}</code>\n{em('book')} Reason: <code>{reason}</code>", reply_markup=admin_menu())
    try:
        await context.bot.send_message(chat_id=target, text=f"{em('skull')} You were <b>banned</b> from <b>{BOT_NAME}</b>.\nReason: <code>{reason}</code>", parse_mode=ParseMode.HTML)
    except Exception:
        pass

async def cmd_unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    args = context.args or []
    if len(args) < 1 or not args[0].isdigit():
        await safe_reply(update, f"{em('bulb')} Usage: /unban &lt;user_id&gt;", reply_markup=admin_menu())
        return
    target = int(args[0])
    set_user_record(target, banned=False, ban_reason='')
    await safe_reply(update, f"{em('ok')} <b>Unbanned</b> <code>{target}</code>.\n{em('bulb')} Now approve them with /approve if needed.", reply_markup=admin_menu())
    try:
        await context.bot.send_message(chat_id=target, text=f"{em('ok')} You were <b>unbanned</b> in <b>{BOT_NAME}</b>. Ask admin for approval to use the bot.", parse_mode=ParseMode.HTML)
    except Exception:
        pass

async def cmd_users(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    await send_users(update)

async def send_users(update: Update):
    users = all_users()
    if not users:
        await safe_reply(update, f"{em('hushed')} No users yet.", reply_markup=admin_menu())
        return
    # sort: admins, approved, banned, others
    def key(r):
        tg = int(r.get('tg_id',0))
        if is_admin(tg): return (0,0)
        if r.get('banned'): return (2,0)
        if float(r.get('approved_until',0) or 0) > time.time(): return (1, -float(r.get('approved_until',0)))
        return (3,0)
    users.sort(key=key)
    lines = [f"{em('book')} <b>Users</b> ({len(users)})\n"]
    for r in users[:40]:
        tg = int(r.get('tg_id',0))
        lines.append(f"{status_line_for_user(tg)} — {user_label(r)}")
    if len(users) > 40:
        lines.append(f"\n... and {len(users)-40} more")
    await safe_reply(update, "\n".join(lines), reply_markup=admin_menu())

async def cmd_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await require_admin(update):
        return
    msg = " ".join(context.args).strip() if context.args else ""
    if not msg:
        await safe_reply(update, f"{em('bulb')} Usage: /broadcast &lt;message&gt;", reply_markup=admin_menu())
        return
    users = all_users()
    sent = 0
    for r in users:
        tg = int(r.get('tg_id',0))
        try:
            await context.bot.send_message(chat_id=tg, text=f"{em('bulb')} <b>Broadcast from {BOT_NAME}</b>\n\n{msg}", parse_mode=ParseMode.HTML)
            sent += 1
        except Exception:
            pass
    await safe_reply(update, f"{em('ok')} Broadcast sent to <b>{sent}</b> users.", reply_markup=admin_menu())

# ----------------- callback router -----------------

async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    u = update.effective_user
    await ensure_user(update)
    data = q.data or ""

    # public buttons
    if data == "menu:myid":
        await safe_reply(update, f"{em('eye')} Your Telegram ID: <code>{u.id}</code>", reply_markup=back_menu(u.id))
        return
    if data == "menu:help":
        await cmd_help(update, context)
        return
    if data == "menu:home":
        await safe_reply(update, welcome_text(u), reply_markup=main_menu(u.id))
        return

    # gated
    if data in ("menu:status","menu:teams","menu:accounts","menu:logs","menu:startguild","menu:pause","menu:restart"):
        if not await require_approved(update):
            return

    if data == "menu:status":
        await send_status(update); return
    if data == "menu:teams":
        await send_teams(update); return
    if data == "menu:accounts":
        await send_accounts(update); return
    if data == "menu:logs":
        context.args = []
        await cmd_logs(update, context); return

    if data == "menu:startguild":
        context.user_data['flow'] = 'await_clan'
        context.user_data['guild'] = {}
        await safe_reply(update,
            f"{em('fire')} <b>Start Guild Bots</b>\n\n"
            f"{em('book')} Step 1/3: Send the <b>Clan / Guild ID</b> (numbers).\n\n"
            f"{em('bulb')} Example: <code>3101807266</code>",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="menu:home")]]))
        return

    if data == "menu:pause":
        # show pause/resume options
        accounts = list(core.bot_state.accounts.keys())
        rows = [
            [InlineKeyboardButton("⏸ Pause ALL", callback_data="act:pauseall"),
             InlineKeyboardButton("▶ Resume ALL", callback_data="act:resumeall")],
        ]
        # list a few accounts
        for k in accounts[:10]:
            a = core.bot_state.accounts.get(k, {})
            label = f"{'▶' if a.get('is_paused') else '⏸'} {a.get('nickname') or k}"
            rows.append([InlineKeyboardButton(label[:40], callback_data=f"act:toggle:{k}")])
        rows.append([InlineKeyboardButton("⬅ Back", callback_data="menu:home")])
        await safe_reply(update, f"{em('sleep')} <b>Pause / Resume</b>\n{em('bulb')} Tap an account to toggle, or use ALL.", reply_markup=InlineKeyboardMarkup(rows))
        return

    if data == "menu:restart":
        accounts = list(core.bot_state.accounts.keys())
        rows = []
        for k in accounts[:20]:
            a = core.bot_state.accounts.get(k, {})
            label = f"🔄 {a.get('nickname') or k}"
            rows.append([InlineKeyboardButton(label[:40], callback_data=f"act:restart:{k}")])
        if not rows:
            await safe_reply(update, f"{em('hushed')} No accounts to restart.", reply_markup=back_menu(u.id))
            return
        rows.append([InlineKeyboardButton("⬅ Back", callback_data="menu:home")])
        await safe_reply(update, f"{em('reload')} <b>Restart account</b>\nTap an account:", reply_markup=InlineKeyboardMarkup(rows))
        return

    if data == "act:pauseall":
        if not await require_approved(update): return
        accs = list(core.bot_state.accounts.keys())
        for k in accs: core.bot_state.toggle_pause(k, True)
        await safe_reply(update, f"{em('ok')} Paused <b>{len(accs)}</b> accounts.", reply_markup=main_menu(u.id)); return
    if data == "act:resumeall":
        if not await require_approved(update): return
        accs = list(core.bot_state.accounts.keys())
        for k in accs: core.bot_state.toggle_pause(k, False)
        await safe_reply(update, f"{em('ok')} Resumed <b>{len(accs)}</b> accounts.", reply_markup=main_menu(u.id)); return
    if data.startswith("act:toggle:"):
        if not await require_approved(update): return
        uid = data.split(":",2)[2]
        new_state = core.bot_state.toggle_pause(uid)
        await safe_reply(update, f"{em('ok')} <code>{uid}</code> paused: <b>{new_state}</b>", reply_markup=main_menu(u.id)); return
    if data.startswith("act:restart:"):
        if not await require_approved(update): return
        uid = data.split(":",2)[2]
        ok = await relaunch_account(uid)
        await safe_reply(update, (f"{em('ok')} Restart requested for <code>{uid}</code>." if ok else f"{em('cross')} Could not restart <code>{uid}</code>."), reply_markup=main_menu(u.id)); return

    # start-guild flow callbacks
    if data.startswith("region:"):
        if not await require_approved(update): return
        region = data.split(":",1)[1]
        flow = context.user_data.get('flow')
        guild = context.user_data.setdefault('guild', {})
        if flow != 'await_region':
            await safe_reply(update, f"{em('cross')} Flow expired. Start again.", reply_markup=main_menu(u.id)); return
        guild['region'] = region
        context.user_data['flow'] = 'await_count'
        await safe_reply(update,
            f"{em('ok')} Region: <b>{region}</b>\n\n"
            f"{em('book')} Step 3/3: Select <b>bot count</b> (minimum 4).\n"
            f"{em('star')} Default is <b>4</b>.",
            reply_markup=bot_count_menu())
        return

    if data.startswith("count:"):
        if not await require_approved(update): return
        count = int(data.split(":",1)[1])
        guild = context.user_data.get('guild', {})
        clan_id = guild.get('clan_id')
        region = guild.get('region', 'BD')
        if not clan_id:
            await safe_reply(update, f"{em('cross')} Flow expired. Start again.", reply_markup=main_menu(u.id)); return
        context.user_data['flow'] = None
        context.user_data['guild'] = {}
        await start_guild_action(update, context, clan_id, count, region)
        return

    # admin
    if data == "menu:admin":
        if not await require_admin(update): return
        await safe_reply(update, f"{em('cool')} <b>Admin Panel</b>\n{em('bulb')} Choose an action.", reply_markup=admin_menu()); return
    if data == "admin:users":
        if not await require_admin(update): return
        await send_users(update); return
    if data == "admin:allstatus":
        if not await require_admin(update): return
        await send_status(update); return
    if data == "admin:approve_help":
        if not await require_admin(update): return
        await safe_reply(update, f"{em('bulb')} Use:\n<code>/approve &lt;user_id&gt; &lt;duration&gt;</code>\nExample: <code>/approve 123456789 7d</code>\nDurations: 30m, 2h, 12h, 7d, 30d, perm", reply_markup=admin_menu()); return
    if data == "admin:revoke_help":
        if not await require_admin(update): return
        await safe_reply(update, f"{em('bulb')} Use: <code>/revoke &lt;user_id&gt;</code>", reply_markup=admin_menu()); return
    if data == "admin:ban_help":
        if not await require_admin(update): return
        await safe_reply(update, f"{em('bulb')} Use: <code>/ban &lt;user_id&gt; [reason]</code>", reply_markup=admin_menu()); return
    if data == "admin:unban_help":
        if not await require_admin(update): return
        await safe_reply(update, f"{em('bulb')} Use: <code>/unban &lt;user_id&gt;</code>", reply_markup=admin_menu()); return

    # fallback
    await safe_reply(update, f"{em('hushed')} Unknown action. Use /start.", reply_markup=main_menu(u.id))


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await ensure_user(update)
    text = (update.effective_message.text or "").strip()
    if text.lower() == "/cancel":
        context.user_data['flow'] = None
        context.user_data['guild'] = {}
        await safe_reply(update, f"{em('ok')} Cancelled.", reply_markup=main_menu(u.id))
        return
    flow = context.user_data.get('flow')
    if flow == 'await_clan':
        if not await require_approved(update): return
        clan_id = text.strip()
        if not clan_id.isdigit():
            await safe_reply(update, f"{em('cross')} Clan ID must be numeric. Send the Clan/Guild ID again.", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("❌ Cancel", callback_data="menu:home")]]))
            return
        context.user_data.setdefault('guild', {})['clan_id'] = clan_id
        context.user_data['flow'] = 'await_region'
        await safe_reply(update,
            f"{em('ok')} Clan ID: <code>{clan_id}</code>\n\n"
            f"{em('book')} Step 2/3: Select <b>region</b>.",
            reply_markup=region_menu())
        return

    # default
    if is_approved(u.id):
        await safe_reply(update, f"{em('bulb')} Use the menu buttons or /help.", reply_markup=main_menu(u.id))
    else:
        await deny(update, u.id)

# ----------------- main -----------------

async def post_init(application: Application):
    # start the core health server
    await core.start_health_server()
    log.info("%s started. Admins: %s", BOT_NAME, sorted(ADMIN_IDS))
    # notify admins
    for aid in ADMIN_IDS:
        try:
            await application.bot.send_message(chat_id=aid, text=f"{em('fire')} <b>{BOT_NAME}</b> is online.\n{em('ok')} Polling started.", parse_mode=ParseMode.HTML)
        except Exception:
            pass

def build_app() -> Application:
    if not BOT_TOKEN:
        raise SystemExit("BOT_TOKEN env var is required")
    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("myid", cmd_myid))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("teams", cmd_teams))
    app.add_handler(CommandHandler("accounts", cmd_accounts))
    app.add_handler(CommandHandler("startguild", cmd_startguild))
    app.add_handler(CommandHandler("pause", cmd_pause))
    app.add_handler(CommandHandler("resume", cmd_resume))
    app.add_handler(CommandHandler("restart", cmd_restart))
    app.add_handler(CommandHandler("logs", cmd_logs))

    app.add_handler(CommandHandler("approve", cmd_approve))
    app.add_handler(CommandHandler("revoke", cmd_revoke))
    app.add_handler(CommandHandler("ban", cmd_ban))
    app.add_handler(CommandHandler("unban", cmd_unban))
    app.add_handler(CommandHandler("users", cmd_users))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CommandHandler("cancel", cmd_cancel))
    app.add_handler(CommandHandler("id", cmd_myid))

    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    return app


if __name__ == "__main__":
    application = build_app()
    # Python 3.14 removed implicit event-loop creation in get_event_loop().
    # Create + install a loop before PTB's run_polling() touches it.
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())
    application.run_polling(drop_pending_updates=True)
