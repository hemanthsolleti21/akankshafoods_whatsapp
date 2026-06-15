from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    APP_NAME: str
    SECRET_KEY: str

    BATCH_SIZE: int = 5000
    INTERVAL_MINUTES: int = 60

    # MSG91
    MSG91_AUTH_KEY: str
    MSG91_WHATSAPP_URL: str 
    MSG91_SENDER_NUMBER: str
    MSG91_ORDER_ACCEPTED_TEMPLATE_ID: str
    MSG91_FOOD_PREPARING_TEMPLATE_ID: str
    MSG91_OUT_FOR_DELIVERY_TEMPLATE_ID: str
    MSG91_DELIVERED_SUCCESSFULLY_TEMPLATE_ID: str
    MSG91_DELAY_MESSAGE_TEMPLATE_ID: str
    MSG91_PAYMENT_SUCCESS_TEMPLATE_ID: str
    MSG91_RESERVATION_CONFIRMATION_TEMPLATE_ID: str
    MSG91_DRIVER_ARRIVED_TEMPLATE_ID: str
    MSG91_PROMO_WEDDING_TEMPLATE_ID: str
    MSG91_BRAND_INTRODUCTION_TEMPLATE_ID: str


@lru_cache()
def get_settings() -> Settings:
    return Settings()


envars = get_settings()