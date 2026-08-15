import os
from unittest.mock import patch
import pytest
from pydantic_settings import SettingsConfigDict
from app.core.config import Settings


class TestZhipuAIProviderConfig:
    def test_defaults_to_zhipuai(self, monkeypatch, tmp_path):
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("ZHIPUAI_API_KEY", raising=False)
        monkeypatch.delenv("ZHIPUAI_BASE_URL", raising=False)
        monkeypatch.delenv("ZHIPUAI_MODEL", raising=False)
        settings = Settings()
        assert settings.zhipuai_api_key == ""
        assert settings.zhipuai_base_url == "https://open.bigmodel.cn/api/paas/v4"
        assert settings.zhipuai_model == "glm-4.5"

    def test_reads_api_key_from_env(self, monkeypatch):
        monkeypatch.setenv("ZHIPUAI_API_KEY", "test-zhipu-key")
        settings = Settings()
        assert settings.zhipuai_api_key == "test-zhipu-key"

    def test_reads_model_from_env(self, monkeypatch):
        monkeypatch.setenv("ZHIPUAI_MODEL", "glm-4.5")
        settings = Settings()
        assert settings.zhipuai_model == "glm-4.5"

    def test_reads_base_url_from_env(self, monkeypatch):
        monkeypatch.setenv("ZHIPUAI_BASE_URL", "https://custom.example.com/v1")
        settings = Settings()
        assert settings.zhipuai_base_url == "https://custom.example.com/v1"

    def test_router_uses_zhipuai_settings(self):
        with patch("app.agents.router.settings") as mock_settings:
            mock_settings.zhipuai_api_key = "key"
            mock_settings.zhipuai_base_url = "https://open.bigmodel.cn/api/paas/v4"
            mock_settings.zhipuai_model = "glm-4.5"
            from app.agents.router import DocumentRouter
            router = DocumentRouter()
            assert router.api_key == "key"
            assert router.base_url == "https://open.bigmodel.cn/api/paas/v4"
            assert router.model == "glm-4.5"

    def test_specialist_uses_zhipuai_settings(self):
        with patch("app.agents.invoice_specialist.settings") as mock_settings:
            mock_settings.zhipuai_api_key = "key"
            mock_settings.zhipuai_base_url = "https://open.bigmodel.cn/api/paas/v4"
            mock_settings.zhipuai_model = "glm-4.5"
            from app.agents.invoice_specialist import InvoiceSpecialist
            specialist = InvoiceSpecialist()
            assert specialist.api_key == "key"
            assert specialist.base_url == "https://open.bigmodel.cn/api/paas/v4"
            assert specialist.model == "glm-4.5"
