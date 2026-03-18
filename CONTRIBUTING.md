# Contributing to LocalFetcher

Thank you for your interest in contributing to LocalFetcher! We welcome bug reports, feature requests, and pull requests.

## How to Report a Bug

1. Check [existing issues](https://github.com/YOUR_USERNAME/LocalFetcher/issues) to avoid duplicates
2. Create a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs. actual behavior
   - Python version and OS information

## How to Submit a Feature Request

1. Open an issue titled `[FEATURE] Your idea here`
2. Describe the use case and why it's valuable to LocalFetcher
3. Provide any implementation suggestions (optional)

## How to Contribute Code

### Setup

```bash
git clone https://github.com/YOUR_USERNAME/LocalFetcher.git
cd LocalFetcher

# Create virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# or
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### Development Workflow

1. **Create a branch:** `git checkout -b feature/your-feature-name`
2. **Write tests:** Add tests in `tests/` for any new functionality
3. **Run tests:** `pytest` (ensure all 95+ tests pass)
4. **Lint & type check:**
   ```bash
   ruff check src/ tests/
   mypy src/ --config-file mypy.ini
   ```
5. **Commit with clear messages:**
   ```bash
   git add .
   git commit -m "feat: add your feature description"
   ```
6. **Push and open a Pull Request**

### Code Standards

- **Type hints:** Required for all functions and variables
- **Docstrings:** Required for public functions and classes
- **Testing:** Minimum 90% coverage expected (use `pytest --cov`)
- **Security:** No shell execution, input validation on all URLs and paths
- **Architecture:** Maintain strict layer separation (UI ↔ Core ↔ DB)

### Architecture Guidelines

- **UI Layer** (`src/ui/`): CustomTkinter only — ZERO imports from yt_dlp or db
- **Core Layer** (`src/core/`): Business logic only — ZERO imports from UI frameworks
- **Data Layer** (`src/db/`): SQLite operations — Self-contained and thread-safe

## Questions?

Open a discussion or issue if you have questions about code or design decisions.

---

**License:** MIT — All contributions are provided under the MIT License.
