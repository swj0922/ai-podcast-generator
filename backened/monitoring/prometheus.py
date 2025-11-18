"""
Prometheus监控模块
用于收集和暴露系统关键指标
"""
import time
import os
from prometheus_client import Counter, Histogram, Gauge, Summary, generate_latest, CollectorRegistry, CONTENT_TYPE_LATEST
from prometheus_client.core import CollectorRegistry
from prometheus_client.exposition import start_http_server
from typing import Dict, Any, Optional
import json

class PrometheusMetrics:
    def __init__(self):
        self.registry = CollectorRegistry()
        self.model_requests_counter = Counter(
            'model_requests_total',
            'Total model requests by model type',
            ['model_name', 'function_name'],
            registry=self.registry
        )
        self.model_response_histogram = Histogram(
            'model_response_time_seconds',
            'Model response time in seconds',
            ['model_name', 'function_name'],
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0, 120.0],
            registry=self.registry
        )
        self.token_usage_counter = Counter(
            'model_tokens_total',
            'Total token usage by model and type',
            ['model_name', 'token_type'],
            registry=self.registry
        )
        self.model_errors_counter = Counter(
            'model_errors_total',
            'Total model errors by model and error type',
            ['model_name', 'error_type', 'function_name'],
            registry=self.registry
        )
        self.pipeline_duration_histogram = Histogram(
            'pipeline_duration_seconds',
            'Time taken for complete podcast generation pipeline',
            ['language'],
            buckets=[30.0, 60.0, 120.0, 300.0, 600.0, 1200.0, 1800.0, 3600.0],
            registry=self.registry
        )
        self.pipeline_step_duration = Histogram(
            'pipeline_step_duration_seconds',
            'Time taken for each pipeline step',
            ['step_name'],
            buckets=[10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1200.0],
            registry=self.registry
        )
        self.content_length_gauge = Gauge(
            'content_length',
            'Length of generated content',
            ['content_type', 'metric_type'],
            registry=self.registry
        )
        self.function_usage_counter = Counter(
            'function_usage_total',
            'Total usage of different functions',
            ['function_name'],
            registry=self.registry
        )
        self.upload_result_counter = Counter(
            'upload_results_total',
            'Total upload results by status',
            ['status'],
            registry=self.registry
        )
        self.upload_file_size_histogram = Histogram(
            'upload_file_size_bytes',
            'Size of uploaded files in bytes',
            buckets=[1024*1024, 5*1024*1024, 10*1024*1024, 20*1024*1024, 50*1024*1024, 100*1024*1024],
            registry=self.registry
        )
        self.system_info = Gauge(
            'system_info',
            'System information',
            ['info_type'],
            registry=self.registry
        )
        self.system_info.labels(info_type='start_time').set(time.time())
        self.system_info.labels(info_type='version').set(1.0)

    def record_model_request(self, model_name: str, function_name: str, duration: float, 
                           prompt_tokens: int = 0, completion_tokens: int = 0,
                           error_type: Optional[str] = None):
        self.model_requests_counter.labels(model_name=model_name, function_name=function_name).inc()
        self.model_response_histogram.labels(model_name=model_name, function_name=function_name).observe(duration)
        if prompt_tokens > 0:
            self.token_usage_counter.labels(model_name=model_name, token_type='prompt').inc(prompt_tokens)
        if completion_tokens > 0:
            self.token_usage_counter.labels(model_name=model_name, token_type='completion').inc(completion_tokens)
        if error_type:
            self.model_errors_counter.labels(
                model_name=model_name, 
                error_type=error_type,
                function_name=function_name
            ).inc()

    def record_pipeline_duration(self, language: str, duration: float):
        self.pipeline_duration_histogram.labels(language=language).observe(duration)

    def record_pipeline_step_duration(self, step_name: str, duration: float):
        self.pipeline_step_duration.labels(step_name=step_name).observe(duration)

    def record_content_length(self, content_type: str, characters: int, words: int):
        self.content_length_gauge.labels(content_type=content_type, metric_type='characters').set(characters)
        self.content_length_gauge.labels(content_type=content_type, metric_type='words').set(words)

    def record_function_usage(self, function_name: str):
        self.function_usage_counter.labels(function_name=function_name).inc()

    def record_upload_result(self, success: bool, file_size: int):
        status = 'success' if success else 'failure'
        self.upload_result_counter.labels(status=status).inc()
        self.upload_file_size_histogram.observe(file_size)

    def get_metrics(self) -> str:
        return generate_latest(self.registry).decode('utf-8')

    def start_server(self, port: int = 8000):
        start_http_server(port, registry=self.registry)

metrics = PrometheusMetrics()

def monitor_model_call(model_name_attr='model_name'):
    def decorator(func):
        def wrapper(*args, **kwargs):
            model_name = getattr(args[0], model_name_attr, 'unknown')
            function_name = func.__name__
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                prompt_tokens = 0
                completion_tokens = 0
                if isinstance(result, dict):
                    usage_metadata = result.get('usage_metadata', {})
                    if isinstance(usage_metadata, dict):
                        prompt_tokens = usage_metadata.get('prompt_tokens', 0)
                        completion_tokens = usage_metadata.get('completion_tokens', 0)
                duration = time.time() - start_time
                metrics.record_model_request(
                    model_name=model_name,
                    function_name=function_name,
                    duration=duration,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                error_type = type(e).__name__
                metrics.record_model_request(
                    model_name=model_name,
                    function_name=function_name,
                    duration=duration,
                    error_type=error_type
                )
                raise
        return wrapper
    return decorator

def monitor_pipeline_step(step_name):
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                metrics.record_pipeline_step_duration(step_name, duration)
                return result
            except Exception as e:
                duration = time.time() - start_time
                metrics.record_pipeline_step_duration(step_name, duration)
                raise
        return wrapper
    return decorator

def monitor_function_usage(func_name=None):
    def decorator(func):
        name = func_name or func.__name__
        def wrapper(*args, **kwargs):
            metrics.record_function_usage(name)
            return func(*args, **kwargs)
        return wrapper
    return decorator

def add_test_data():
    metrics.record_model_request(
        model_name="test_model",
        function_name="test_function",
        duration=1.5,
        prompt_tokens=100,
        completion_tokens=50
    )
    metrics.record_pipeline_duration(
        language="zh",
        duration=300.0
    )
    metrics.record_function_usage("test_function")
    return "Test data added"
