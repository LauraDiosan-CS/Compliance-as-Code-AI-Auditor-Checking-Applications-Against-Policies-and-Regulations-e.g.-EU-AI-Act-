"""Telemetry sinks (Azure Monitor through the OpenTelemetry exporter)."""


def monitor_sink(stream: str):
    from azure.monitor.opentelemetry.exporter import AzureMonitorLogExporter

    return AzureMonitorLogExporter.from_connection_string_env(stream_name=stream)
