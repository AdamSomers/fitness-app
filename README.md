# Fitness Training App

A Streamlit-based fitness training app that uses Claude API for personalized workout generation and freeform workout log parsing.

## Setup

1. Create and activate a virtual environment:
   ```bash
   uv venv
   source .venv/bin/activate  # On macOS/Linux
   # or: .venv\Scripts\activate  # On Windows
   ```

2. Install dependencies:
   ```bash
   uv pip install -r requirements.txt
   ```

3. Create a `.env` file with your Anthropic API key:
   ```
   ANTHROPIC_API_KEY=your_key_here
   ```

## Running the App

Start the Streamlit server:
```bash
uv run streamlit run app.py
```

The app will be available at http://localhost:8501

### Seeding Test Data

```bash
uv run python seed.py          # Add sample data
uv run python seed.py --reset  # Clear DB and reseed
```

## Running Tests

```bash
uv run pytest           # Run all tests
uv run pytest -v        # Verbose output
uv run pytest tests/test_parsers.py  # Run specific file
```
