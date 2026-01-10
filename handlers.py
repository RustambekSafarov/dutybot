from telegram import Update
from telegram.ext import ContextTypes
from tinydb import TinyDB, Query
import logging
from datetime import time,datetime

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    current_jobs = context.job_queue.get_jobs_by_name('minute_update')
    for job in current_jobs:
        job.schedule_removal()
    print(update.effective_chat.id)
    context.job_queue.run_daily(
        rotate,
        time=time(hour=10,minute=0,second=0),
        data=update.effective_chat.id,
        name='Daily duty assignment'
    )

    db = TinyDB('db.json')
    username = update.message.from_user.username
    name = update.message.chat.first_name

    if update.message.chat.type=='supergroup':
        name = update.message.from_user.first_name
    
    users = [item['username'] for item in db.all()]
    
    if username.lower() not in users:
        db.insert({'username':username.lower(),'status':'normal','name':name})
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Hi there, {name}\n\nYou've been registered for duty rotation.\nYou'll receive a notification when it's your turn.")
        return
    else:
        logging.info(update.message)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Hi again, {name}\n\nYou're already registered for duty rotation.")
        return

async def add_duty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    username = ' '.join(context.args).lower()
    db = TinyDB('db.json')
    user = ''
    if update.message.chat.type == 'supergroup':
        user = update.message.from_user.username
    else:
        user = update.message.chat.username
    usernames = [item['username'] for item in db.all()]
    users = db.all()
    if user.lower() != 'rustambek_safarov':
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"⛔ You don't have permission to use this command.\nOnly administrators can register the new user.")
        logging.info('Admin status required')
        return
    
    if username in usernames:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f'User already exist')
        return
    
    db.insert({'username':username,'status':'normal','name':'None'})
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f'{username} has successfully registered.')
    return

async def remove(update:Update, context: ContextTypes.DEFAULT_TYPE):
    name = ' '.join(context.args).title()
    db = TinyDB('db.json')
    User = Query()
    x = db.remove(User.name==name)
    if len(x)>0:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f'{name} has removed from duty rotation.')
    else:
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f'User not found')
    return

async def all_duties(update: Update, context: ContextTypes.DEFAULT_TYPE):
    db = TinyDB('db.json')
    dbToday = TinyDB('today.json')
    User = Query()
    normal_users = db.search(User.status=='normal')
    skip_users = db.search(User.status=='skip')
    users = normal_users+skip_users
    
    today_record = dbToday.all()
    
    if len(users) == 0:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text='⚠️ No users registered for duty rotation yet!'
        )
        return
    
    # Get current duty holder
    current_duty = today_record[0]['today'] if len(today_record) > 0 else None
    current_index = today_record[0].get('index', 0) if len(today_record) > 0 else 0
    
    # Build the message
    message = '👥 • Duty Roster •\n\n'
    
    for i, user in enumerate(users):
        username = user['name']
        
        if current_duty and username == current_duty:
            # Current duty holder - highlighted
            message += f'{i+1}. {username.title()} - On Duty\n'
        else:
            # Regular user
            message += f'{i+1}. {username.title()}\n'
    
    
    message += f'\n📊 Total: {len(users)} member(s)'
    
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=message
    )

async def rotate(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.data
    dbToday = TinyDB('today.json')
    db = TinyDB('db.json')
    User = Query()
    normal_users = db.search(User.status=='normal')
    skip_users = db.search(User.status=='skip')
    users = normal_users+skip_users
    
    if len(users) == 0:
        await context.bot.send_message(
            chat_id=chat_id,
            text='⚠️ No users registered for duty rotation!'
        )
        return
    
    last_duty = dbToday.all()
    
    if len(last_duty) == 0:
        # First initialization
        current_user = users[0]['username']
        dbToday.insert({
            'today': current_user,
        })
        
        message = f'📋 *Today\'s Duty Assignment*\n\n'
        message += f'👤 On duty: @{current_user.title()}\n'
        message += f'📅 Date: {datetime.now().strftime('%Y-%m-%d')}'
        
        await context.bot.send_message(
            chat_id=chat_id,
            text=message,
        )
        return
    last_duty = last_duty[0]['today']
    indx = 0
    for i in range(len(users)):
        if users[i]['username']==last_duty:
            indx = i
            break
    
    if indx==len(users)-1:
        users = sorted(users, key=lambda x: x.doc_id)
        db.truncate()
        for user in users:
            db.insert(user)
        db.update({'status':'normal'},User.status=='skip')
    
    next_index = (indx+1)%len(users)
    next_duty = users[next_index]['username']
    dbToday.update({'today':next_duty})
    message = f'📋 *Today\'s Duty Assignment*\n\n'
    message += f'👤 On duty: @{next_duty.title()}\n'
    message += f'📅 Date: {datetime.now().strftime('%Y-%m-%d')}'
    
    await context.bot.send_message(
        chat_id=chat_id,
        text=message,
    )
    return

async def today(update: Update,context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    dbToday = TinyDB('today.json')

    last_duty = dbToday.all()
    
    last_duty = last_duty[0]['today']
    
    message = f'📋 *Today\'s Duty Assignment*\n\n'
    message += f'👤 On duty: @{last_duty.title()}\n'
    message += f'📅 Date: {datetime.now().strftime('%Y-%m-%d')}'
    
    await context.bot.send_message(
        chat_id=chat_id,
        text=message,
    )
    return

async def skip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Skip current duty holder and move them to end of rotation"""
    dbToday = TinyDB('today.json')
    db = TinyDB('db.json')
    User = Query()
    user = ''
    users = db.all()
    last_duty = dbToday.all()
    if update.message.chat.type == 'supergroup':
        user = update.message.from_user.username
    else:
        user = update.message.chat.username
    
    if user.lower() != 'rustambek_safarov':
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"⛔ You don't have permission to use this command.\nOnly administrators can register the new user.\n\nContact with @Rustambek_Safarov")
        logging.info('Admin status required')
        return
    
    # Validation
    if len(users) == 0:
        await update.message.reply_text('⚠️ No users registered!')
        return
    
    if len(users) < 2:
        await update.message.reply_text('⚠️ Need at least 2 users to skip duty!')
        return
    
    if len(last_duty) == 0:
        await update.message.reply_text('⚠️ No active duty assignment!')
        return
    
    # Get current duty holder
    current_duty = last_duty[0]['today']
    
    # Find current duty holder's index
    current_index = 0
    for i in range(len(users)):
        if users[i]['username'] == current_duty:
            current_index = i
            break
    
    db.update({'status':'skip'},User.username==current_duty)
    
    # Assign duty to next person (now at same index position)
    if current_index==len(users)-1:
        current_index = -1
    next_duty = users[current_index+1]['username']
    
    # Update today's duty
    dbToday.update({'today': next_duty})
    
    # Send confirmation message
    message = f'⏭️ *Duty Skipped*\n\n'
    message += f'❌ Skipped: @{current_duty.title()}\n'
    message += f'✅ Now on duty: @{next_duty.title()}\n'
    message += f'📅 Date: {datetime.now().strftime("%Y-%m-%d")}\n\n'
    message += f'📝 @{current_duty.title()} moved to end of rotation'
    
    await update.message.reply_text(message)

async def skip_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Skip current duty holder and move them to end of rotation"""
    dbToday = TinyDB('today.json')
    db = TinyDB('db.json')
    User = Query()
    user = ''
    users = db.all()
    last_duty = dbToday.all()
    if update.message.chat.type == 'supergroup':
        user = update.message.from_user.username
    else:
        user = update.message.chat.username
    
    if user.lower() != 'rustambek_safarov':
        await context.bot.send_message(chat_id=update.effective_chat.id, text=f"⛔ You don't have permission to use this command.\nOnly administrators can register the new user.\n\nContact with @Rustambek_Safarov")
        logging.info('Admin status required')
        return
    
    # Validation
    if len(users) == 0:
        await update.message.reply_text('⚠️ No users registered!')
        return
    
    if len(users) < 2:
        await update.message.reply_text('⚠️ Need at least 2 users to skip duty!')
        return
    
    if len(last_duty) == 0:
        await update.message.reply_text('⚠️ No active duty assignment!')
        return
    
    # Get current duty holder
    current_duty = last_duty[0]['today']
    
    # Find current duty holder's index
    current_index = 0
    for i in range(len(users)):
        if users[i]['username'] == current_duty:
            current_index = i
            break
    
    #just skip 
    # db.update({'status':'skip'},User.username==current_duty)
    
    # Assign duty to next person (now at same index position)
    if current_index==len(users)-1:
        current_index = -1
    next_duty = users[current_index+1]['username']
    
    # Update today's duty
    dbToday.update({'today': next_duty})
    
    # Send confirmation message
    message = f'⏭️ *Duty Skipped*\n\n'
    message += f'❌ Skipped: @{current_duty.title()}\n'
    message += f'✅ Now on duty: @{next_duty.title()}\n'
    message += f'📅 Date: {datetime.now().strftime("%Y-%m-%d")}\n\n'
    message += f'📝 @{current_duty.title()} skipped.'
    
    await update.message.reply_text(message)
