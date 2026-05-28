# ConsoleMonitor - Console Output Monitor

![ConsoleMonitor Icon](static/ConsoleMonitor.png)

System console output monitoring and capture for real-time viewing of application logs and output.

## Description

The `ConsoleMonitor` module provides comprehensive console output monitoring for the osysHome platform. It captures stdout, stderr, logging output, and system console messages for real-time viewing.

## Main Features

- ✅ **Output Capture**: Capture stdout and stderr streams
- ✅ **Logging Capture**: Intercept logging output
- ✅ **Real-Time Viewing**: WebSocket-based real-time updates
- ✅ **Buffer Management**: Configurable output buffer
- ✅ **Multiple Capture Methods**: Various capture techniques for maximum coverage

## Admin Panel

The module provides a web interface for:
- Viewing captured console output
- Real-time output streaming
- Buffer management
- Monitoring control

## Capture Methods

1. **Stream Capture**: Direct stdout/stderr interception
2. **OS Write Patch**: System-level write interception
3. **Logger Capture**: Python logging handler interception
4. **Execute Capture**: Command execution output capture

## Configuration

- **Max Buffer Size**: Maximum number of lines in buffer (default: 1000)
- **Monitoring Enabled**: Enable/disable monitoring
- **Send Data**: Enable/disable WebSocket updates

## Usage

### Starting Monitoring

1. Navigate to ConsoleMonitor module
2. Enable monitoring
3. View real-time console output
4. Output streams via WebSocket

## Technical Details

- **Stream Interception**: Monkey patching of Python streams
- **Threading**: Thread-safe buffer management
- **WebSocket**: Real-time output streaming
- **Buffer**: Circular buffer for output storage

## Version

Current version: **1.0**

## Category

System

## Actions

The module provides the following actions:
- `cycle` - Background monitoring cycle

## Requirements

- Flask
- WebSocket support
- osysHome core system

## Author

osysHome Team

## License

See the main osysHome project license

