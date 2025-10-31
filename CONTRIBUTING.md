# Contributing to Quantum-Resilient Cloud Storage

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to this project.

## 🎯 Ways to Contribute

- **Bug Reports**: File issues for bugs you encounter
- **Feature Requests**: Suggest new features or improvements
- **Code Contributions**: Submit pull requests with fixes or features
- **Documentation**: Improve docs, guides, or examples
- **Testing**: Add test cases or improve test coverage
- **Security**: Report security vulnerabilities (see Security Policy)

## 🚀 Getting Started

### 1. Fork and Clone

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR-USERNAME/Quantum-Resilient-Cloud-Storage.git
cd Quantum-Resilient-Cloud-Storage

# Add upstream remote
git remote add upstream https://github.com/ORIGINAL-OWNER/Quantum-Resilient-Cloud-Storage.git
```

### 2. Set Up Development Environment

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv pip install -r requirements.txt
uv pip install -e .

# Install development tools
uv pip install pytest pytest-cov ruff black isort mypy

# Install liboqs-python
uv pip install liboqs-python
```

### 3. Start Services

```bash
# Start MinIO and app
docker-compose up -d

# Or run locally
uvicorn app.main:app --reload
```

## 📝 Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

Branch naming conventions:
- `feature/` - New features
- `fix/` - Bug fixes
- `docs/` - Documentation updates
- `refactor/` - Code refactoring
- `test/` - Test additions/improvements

### 2. Make Changes

- Write clear, concise code
- Follow existing code style
- Add docstrings to functions/classes
- Update documentation as needed
- Add tests for new functionality

### 3. Test Your Changes

```bash
# Run all tests
pytest -v

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific tests
pytest tests/test_crypto.py -v

# Test E2E flow
./demo/run_demo.sh
```

### 4. Format and Lint

```bash
# Format code
black app/ tests/
isort app/ tests/

# Check linting
ruff check app/ tests/

# Type checking (optional)
mypy app/
```

### 5. Commit Changes

```bash
git add .
git commit -m "type: brief description"
```

Commit message format:
- `feat:` - New feature
- `fix:` - Bug fix
- `docs:` - Documentation changes
- `test:` - Test additions/changes
- `refactor:` - Code refactoring
- `style:` - Code style changes
- `chore:` - Maintenance tasks

Examples:
```
feat: add SQLite metadata backend support
fix: resolve key decapsulation error for large files
docs: update README with production deployment guide
test: add unit tests for key rotation
```

### 6. Push and Create PR

```bash
# Push to your fork
git push origin feature/your-feature-name

# Go to GitHub and create a Pull Request
# Fill out the PR template
```

## ✅ Pull Request Guidelines

### Before Submitting

- [ ] Tests pass locally (`pytest -v`)
- [ ] Code is formatted (`black` and `isort`)
- [ ] No linting errors (`ruff check`)
- [ ] Documentation updated if needed
- [ ] CHANGELOG updated (if applicable)
- [ ] Commit messages follow convention

### PR Description

Include:
- **What**: What does this PR do?
- **Why**: Why is this change needed?
- **How**: How does it work?
- **Testing**: How did you test it?
- **Screenshots**: If UI changes

### Review Process

1. Automated checks run (GitHub Actions)
2. Maintainer reviews code
3. Address any requested changes
4. Once approved, PR will be merged

## 🧪 Testing Guidelines

### Writing Tests

- Place tests in `tests/` directory
- Name test files `test_*.py`
- Name test functions `test_*`
- Use pytest fixtures for setup/teardown
- Aim for >80% code coverage

### Test Structure

```python
import pytest

class TestFeature:
    """Tests for feature X"""
    
    @pytest.fixture
    def setup_data(self):
        """Setup test data"""
        return {"key": "value"}
    
    def test_basic_functionality(self, setup_data):
        """Test basic functionality"""
        result = function_under_test(setup_data)
        assert result == expected_value
    
    def test_error_handling(self):
        """Test error cases"""
        with pytest.raises(ValueError):
            function_that_should_fail()
```

## 📖 Documentation Guidelines

### Code Documentation

```python
def function_name(param1: str, param2: int) -> bool:
    """
    Brief description of function.
    
    Longer description if needed, explaining the purpose
    and behavior of the function.
    
    Args:
        param1: Description of param1
        param2: Description of param2
    
    Returns:
        Description of return value
    
    Raises:
        ValueError: When param1 is empty
    
    Example:
        >>> result = function_name("test", 42)
        >>> print(result)
        True
    """
    pass
```

### README Updates

- Keep README up-to-date with changes
- Update examples if API changes
- Add new features to feature list

## 🎨 Code Style

### Python Style Guide

- Follow PEP 8
- Use type hints where possible
- Maximum line length: 100 characters
- Use meaningful variable names
- Avoid magic numbers

### Code Organization

```python
# Standard library imports
import os
import sys

# Third-party imports
import pandas as pd
from fastapi import FastAPI

# Local imports
from app.crypto import KyberKEM
from app.config import settings
```

## 🔒 Security Guidelines

### Reporting Security Issues

**DO NOT** file public issues for security vulnerabilities.

Instead:
1. Email security@example.com (or use GitHub Security tab)
2. Include detailed description
3. Provide steps to reproduce
4. Suggest fix if possible

### Security Best Practices

- Never commit secrets or keys
- Use environment variables for sensitive data
- Validate all user inputs
- Use parameterized queries
- Keep dependencies updated

## 🐛 Bug Reports

### Good Bug Report Includes

- **Title**: Clear, concise summary
- **Description**: What happened vs. what should happen
- **Steps to Reproduce**: Detailed steps
- **Environment**: OS, Python version, Docker version
- **Logs**: Relevant error messages or logs
- **Screenshots**: If applicable

### Example

```markdown
**Title**: File upload fails for files > 50MB

**Description**: When uploading files larger than 50MB, the upload
fails with a timeout error.

**Steps to Reproduce**:
1. Start services with `docker-compose up`
2. Navigate to http://localhost:8000
3. Try to upload a 100MB file
4. Error appears after ~30 seconds

**Environment**:
- OS: Ubuntu 22.04
- Python: 3.11
- Docker: 24.0.5

**Logs**:
```
ERROR - Upload timeout: connection reset
```

**Expected**: File should upload successfully

**Actual**: Timeout error after 30 seconds
```

## 💡 Feature Requests

### Good Feature Request Includes

- **Use Case**: What problem does this solve?
- **Proposed Solution**: How should it work?
- **Alternatives**: What other solutions were considered?
- **Additional Context**: Any other relevant information

## 📋 Checklist for Major Contributions

- [ ] Discussed in GitHub issue first
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] Examples added if needed
- [ ] Performance considered
- [ ] Security implications reviewed
- [ ] Backward compatibility maintained
- [ ] Migration guide provided (if breaking change)

## 🤝 Code Review Process

### For Contributors

- Be open to feedback
- Respond to comments promptly
- Ask questions if unclear
- Update PR based on feedback

### For Reviewers

- Be constructive and respectful
- Explain the "why" behind suggestions
- Approve when ready or request changes
- Merge when all checks pass

## 🏆 Recognition

Contributors will be recognized in:
- GitHub contributors page
- CHANGELOG.md (for significant contributions)
- README.md (for major features)

## 📚 Resources

### Documentation

- [Python Style Guide (PEP 8)](https://pep8.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [pytest Documentation](https://docs.pytest.org/)
- [liboqs Documentation](https://github.com/open-quantum-safe/liboqs)

### Tools

- **Code Formatting**: black, isort
- **Linting**: ruff
- **Type Checking**: mypy
- **Testing**: pytest
- **Package Management**: uv

## ❓ Questions?

- Open a GitHub Discussion
- Check existing issues
- Review documentation in `docs/`

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Quantum-Resilient Cloud Storage! 🚀🔒


