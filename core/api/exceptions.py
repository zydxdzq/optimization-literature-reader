"""API 异常定义模块。"""

class APIClientError(Exception):
    """API 客户端异常基类。"""


class APIConfigError(APIClientError):
    """配置错误异常。"""


class APIRequestError(APIClientError):
    """请求失败异常。"""
