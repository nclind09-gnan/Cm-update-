# CM Toolkit - modern interface pilot

The same CM Toolkit, drawn by Flutter (through Flet) instead of Kivy, to compare
the look on a real phone. It holds Home and the **Bearing Defect Lab**; the other
tools stay in the main app for now.

* The physics is not copied by hand: the build copies `bearing_engine.py`,
  `fault_engine.py` and `bearing_data.py` from the repo root, so both apps give
  the same numbers.
* Built by `.github/workflows/flet-build.yml`. Open the run in the Actions tab and
  download the **cm-toolkit-modern-apk** artifact. It installs next to the main
  app (different package name), so both can be on the phone at once.
* The Kivy app and its build are untouched.

Files: `main.py` (screens), `ui.py` (design tokens and shared pieces, same
palette as `theme.py`), `charts.py` (waveform / spectrum / envelope charts),
`assets/` (app icon and Roboto Mono).
