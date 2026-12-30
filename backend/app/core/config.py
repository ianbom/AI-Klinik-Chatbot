from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: SecretStr
    app_origin: str = "http://localhost:3000"
    admin_login: str
    admin_password: SecretStr = Field(min_length=16)
    data_encryption_key: SecretStr
    lookup_key: SecretStr = Field(min_length=32)
    fonnte_token: SecretStr = SecretStr("")
    fonnte_device: str = ""
    fonnte_webhook_secret: SecretStr = SecretStr("")
    deepseek_api_key: SecretStr = SecretStr("")
    deepseek_model: str = "deepseek-flash"
    clinic_admin_contact: str = Field(default="", pattern=r"^(?:\+?[0-9]{8,15})?$")
    chatbot_test_mode: bool = True
    chatbot_allowed_numbers: str = ""

    def permitted(self, number: str) -> bool:
        return bool(
            number
            and number != self.fonnte_device
            and (
                not self.chatbot_test_mode
                or number in self.chatbot_allowed_numbers.split(",")
            )
        )


config = Config()
WIB = ZoneInfo("Asia/Jakarta")
