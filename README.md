# Stan AI — context preview

This is a portable **component extracted from the private Stan AI prototype**, not the complete Windows application. It prepares bounded coding context for a local model using earlier messages, known project markers, explicitly selected project files, and optional official documentation links.

## What this preview includes

- Bounded conversation context and current-task priority.
- Read-only project recognition and local text retrieval.
- Fixed official documentation catalog: Python, MDN, Godot, Unity, Roblox Studio, Unreal.
- Offline-by-default CLI and small unit tests.

It does not load AI model weights, execute generated code, control games or the desktop, or include the private Stan application configuration. The CLI produces a text prompt locally; using an AI model is separate.

## Requirements

Python 3.10+; Python standard library only. Windows, macOS, or Linux. Windows was used for initial testing; other platforms have not yet been verified.

## Run

    python -B preview.py "Create a pause button" --previous "My own 2D game uses Godot 4"

To inspect a particular project, pass its directory explicitly:

    python -B preview.py "pause menu" --project path/to/your/project --previous "Godot 4"

Optional official documentation retrieval uses fixed public URLs and sends no local files or full prompts:

    python -B preview.py "pause" --previous "Godot" --network

## Tests

    python -B -m unittest discover -s tests -v

## Status

Initial public preview of a portable Stan component. The complete Stan application remains under active development and is not included in this repository. No public usage statistics are claimed. The code and documentation included here are available under the MIT license; see LICENSE. Third-party AI runtimes and models are not distributed or licensed by this repository.

Please do not commit personal configurations, logs, model files, private documents, or credentials.
