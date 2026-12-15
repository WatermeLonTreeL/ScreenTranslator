# translator.py - 真正可取消的翻译
import requests
import json
import hashlib
import random
import os
import time
import threading
from abc import ABC, abstractmethod
from src.config_manager import ConfigManager

# 禁用SSL警告
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class TranslationEngine(ABC):
    @abstractmethod
    def translate(self, text, from_lang='auto', to_lang='zh', cancel_flag=None):
        pass
    
    @abstractmethod
    def get_name(self):
        pass

class GoogleTranslator(TranslationEngine):
    def get_name(self):
        return "Google 翻译"
    
    def translate(self, text, from_lang='auto', to_lang='zh', cancel_flag=None):
        """Google翻译，带取消支持"""
        
        # 先检查取消
        if cancel_flag and cancel_flag.is_set():
            print("[已取消] Google翻译在开始前被取消")
            return {'success': False, 'error': '已取消', 'engine': self.get_name()}
        
        urls = [
            "https://translate.googleapis.com/translate_a/single",
            "https://translate.google.com/translate_a/single",
        ]
        
        for attempt in range(2):  # 只重试2次，总共3次尝试
            if cancel_flag and cancel_flag.is_set():
                print(f"[已取消] Google翻译在第{attempt+1}次尝试前被取消")
                return {'success': False, 'error': '已取消', 'engine': self.get_name()}
            
            url = urls[attempt % len(urls)]
            params = {
                'client': 'gtx', 'sl': from_lang, 'tl': to_lang,
                'dt': 't', 'q': text
            }
            
            try:
                print(f"  Google翻译 尝试 {attempt+1}/3...")
                session = requests.Session()
                session.headers.update({
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                })
                
                # 使用短超时，方便快速取消
                response = session.get(url, params=params, timeout=5, verify=False)
                
                # 请求完成后检查取消
                if cancel_flag and cancel_flag.is_set():
                    print(f"[已取消] Google翻译请求完成但被取消")
                    return {'success': False, 'error': '已取消', 'engine': self.get_name()}
                
                if response.status_code == 200:
                    result = response.json()
                    translated_text = ''
                    if result and len(result) > 0 and result[0]:
                        for sentence in result[0]:
                            if sentence and len(sentence) > 0 and sentence[0]:
                                translated_text += sentence[0]
                    
                    if translated_text:
                        print(f"  Google翻译 成功")
                        return {
                            'success': True,
                            'translated': translated_text,
                            'engine': self.get_name()
                        }
                    else:
                        print(f"  Google翻译 返回空结果")
                
            except requests.exceptions.Timeout:
                print(f"  Google翻译 超时 ({attempt+1}/3)")
            except requests.exceptions.ConnectionError:
                print(f"  Google翻译 连接失败 ({attempt+1}/3)")
            except Exception as e:
                print(f"  Google翻译 错误 ({attempt+1}/3): {e}")
            
            # 重试前检查取消，分段等待
            if attempt < 1:  # 还有下次重试
                for i in range(3):  # 等待1.5秒，每0.5秒检查一次
                    if cancel_flag and cancel_flag.is_set():
                        print(f"[已取消] Google翻译在重试等待中被取消")
                        return {'success': False, 'error': '已取消', 'engine': self.get_name()}
                    time.sleep(0.5)
        
        print(f"  Google翻译 所有尝试失败")
        return {
            'success': False,
            'error': 'Google翻译不可用',
            'engine': self.get_name()
        }

class BaiduTranslator(TranslationEngine):
    def __init__(self, app_id=None, secret_key=None):
        self.app_id = app_id
        self.secret_key = secret_key
        self.api_url = "https://fanyi-api.baidu.com/api/trans/vip/translate"
        
    def get_name(self):
        return "百度翻译"
    
    def translate(self, text, from_lang='auto', to_lang='zh', cancel_flag=None):
        if cancel_flag and cancel_flag.is_set():
            print("[已取消] 百度翻译在开始前被取消")
            return {'success': False, 'error': '已取消', 'engine': self.get_name()}
        
        if not self.app_id or not self.secret_key:
            return {
                'success': False,
                'error': '需要配置百度翻译API',
                'engine': self.get_name()
            }
        
        try:
            if cancel_flag and cancel_flag.is_set():
                print("[已取消] 百度翻译被取消")
                return {'success': False, 'error': '已取消', 'engine': self.get_name()}
            
            print(f"  百度翻译 尝试中...")
            salt = random.randint(32768, 65536)
            sign = hashlib.md5(
                (self.app_id + text + str(salt) + self.secret_key).encode()
            ).hexdigest()
            
            params = {
                'appid': self.app_id, 'q': text,
                'from': from_lang, 'to': to_lang,
                'salt': salt, 'sign': sign
            }
            
            response = requests.get(self.api_url, params=params, timeout=5)
            
            if cancel_flag and cancel_flag.is_set():
                print("[已取消] 百度翻译请求完成但被取消")
                return {'success': False, 'error': '已取消', 'engine': self.get_name()}
            
            result = response.json()
            
            if 'trans_result' in result:
                translated = ''.join([item['dst'] for item in result['trans_result']])
                print(f"  百度翻译 成功")
                return {
                    'success': True,
                    'translated': translated,
                    'engine': self.get_name()
                }
            else:
                print(f"  百度翻译 API错误: {result.get('error_msg', '未知')}")
                    
        except requests.exceptions.Timeout:
            print(f"  百度翻译 超时")
        except Exception as e:
            print(f"  百度翻译 错误: {e}")
        
        return {
            'success': False,
            'error': '百度翻译不可用',
            'engine': self.get_name()
        }

class MultiEngineTranslator:
    def __init__(self):
        self.engines = {}
        self.current_engine = 'google'
        self.cache = {}
        self.fallback_order = ['google', 'baidu']
        self._active_translations = {}  # 追踪活跃翻译
        
        self.engines['google'] = GoogleTranslator()
        self.load_config()
        if 'baidu' not in self.engines:
            self.engines['baidu'] = BaiduTranslator()
    
    def load_config(self):
        try:
            credentials = ConfigManager().get_credential("baidu")
            if credentials.get("app_id") and credentials.get("secret_key"):
                self.engines['baidu'] = BaiduTranslator(
                    credentials['app_id'], credentials['secret_key']
                )
        except Exception as e:
            print(f"加载配置失败: {e}")
    
    def translate(self, text, engine=None, from_lang='auto', to_lang='zh', cancel_flag=None):
        """支持取消的翻译"""
        cache_key = f"{text}:{engine or self.current_engine}:{from_lang}:{to_lang}"
        if cache_key in self.cache and not (cancel_flag and cancel_flag.is_set()):
            print("  使用缓存")
            return self.cache[cache_key]
        
        # 构建引擎尝试列表
        engines_to_try = []
        if engine and engine in self.engines:
            engines_to_try.append(engine)
        if self.current_engine not in engines_to_try:
            engines_to_try.append(self.current_engine)
        for fb in self.fallback_order:
            if fb not in engines_to_try and fb in self.engines:
                engines_to_try.append(fb)
        
        last_error = None
        for eng_name in engines_to_try:
            # 每次尝试前检查取消
            if cancel_flag and cancel_flag.is_set():
                print(f"[已取消] 翻译被取消，跳过 {self.engines.get(eng_name, type('',(),{'get_name': lambda: eng_name})()).get_name() if eng_name in self.engines else eng_name}")
                return {'success': False, 'error': '已取消', 'engine': 'none'}
            
            if eng_name not in self.engines:
                continue
            
            engine_obj = self.engines[eng_name]
            print(f"尝试使用: {engine_obj.get_name()}")
            
            result = engine_obj.translate(text, from_lang, to_lang, cancel_flag)
            
            # 翻译完成后检查取消
            if cancel_flag and cancel_flag.is_set():
                print(f"[已取消] {engine_obj.get_name()}翻译完成但已被取消")
                return {'success': False, 'error': '已取消', 'engine': 'none'}
            
            if result['success']:
                self.cache[cache_key] = result
                if len(self.cache) > 100:
                    self.cache.pop(next(iter(self.cache)))
                return result
            else:
                if result.get('error') == '已取消':
                    return result
                last_error = result
                print(f"  {engine_obj.get_name()} 失败，尝试下一个...")
        
        return last_error or {'success': False, 'error': '所有翻译引擎不可用', 'engine': 'none'}
    
    def switch_engine(self, engine_name):
        if engine_name in self.engines:
            self.current_engine = engine_name
            return True
        return False
    
    def get_available_engines(self):
        return list(self.engines.keys())
    
    def get_current_engine(self):
        if self.current_engine in self.engines:
            return self.engines[self.current_engine].get_name()
        return "未知引擎"
