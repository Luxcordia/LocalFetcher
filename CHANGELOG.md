# Changelog

All notable changes to LocalFetcher will be documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [1.0.0] — 2026-03-18

### Added
- Desktop GUI built with CustomTkinter (dark theme, history panel, format selector)
- FastAPI REST API (`POST /api/v1/download`, `GET /api/v1/status/{id}`) on `127.0.0.1:8081`
- Chrome Extension (Manifest V3) — grabs active tab URL, posts to local API
- SQLite persistence with connection-per-call threading safety
- Background download worker via FastAPI `BackgroundTasks`
- Security hardening: URL validation, private IP blocking, shell metacharacter rejection, path traversal prevention
- 95-test battery across 6 modules (core, DB, GUI, API, security batteries)
- GitHub Actions CI/CD — multi-OS (Ubuntu/Windows/macOS), Python 3.10–3.12
- MIT License — Copyright © 2026 Luxcordia
