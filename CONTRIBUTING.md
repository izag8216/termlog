# Contributing to termlog

Thank you for your interest in contributing to termlog!

## Development Setup

```bash
git clone https://github.com/izag8216/termlog.git
cd termlog
python -m venv venv
source venv/bin/activate  # on Windows: venv\Scripts\activate
pip install -e ".[dev]"
```

## Running Tests

```bash
pytest tests/ -v
```

## Code Style

- Follow PEP 8
- Use type hints where possible
- Add docstrings to public functions

## Pull Request Process

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Bug Reports

Please include:
- Python version
- termlog version
- Steps to reproduce
- Expected vs actual behavior
