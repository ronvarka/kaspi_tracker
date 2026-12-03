"Rename file config.py"
class Config:
    # notifier.py
    BOT_TOKEN = "TOKEN_FROM_BOTFATHER"
    CHAT_ID = "USER_CHAT_ID" # Get information from @userinfobot
    # kaspi_service
    CONN_URL = "postgresql://<USER>:<PASSWORD>@<HOST>:<PORT>/<BD_NAME>"
    DEBUG_MODE = False
    AVG_PRICE_WINDOW = 300 # Number of records for calculate avg_price
