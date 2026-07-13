# Progress Patch Notes

This build is Python 3.9 compatible and adds visible progress during long Ollama runs.

You will now see:

- Numbered progress steps with elapsed time
- Current factory cycle
- Current agent name
- Current model role/model before each Ollama request
- Prompt size in characters
- Live dots while Ollama streams output
- Completion timing and response size

If it looks slow, open another CMD and run:

```bat
ollama ps
```

That shows whether Ollama is actively running a model.
