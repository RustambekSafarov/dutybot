import logging
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler,filters
import os
from dotenv import load_dotenv

from handlers import skip_list, start, add_duty, remove, all_duties, today, skip

load_dotenv()
token = os.getenv('token')

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logging.info('Application started')


application = ApplicationBuilder().token(token).build()
application.add_handler(CommandHandler('start', start))
application.add_handler(CommandHandler('add',add_duty))
application.add_handler(CommandHandler('remove',remove))
application.add_handler(CommandHandler('list',all_duties))
application.add_handler(CommandHandler('today',today))
application.add_handler(CommandHandler('skip',skip))
application.add_handler(CommandHandler('next',skip_list))

application.run_polling()
