# reproduce

v2, the commands in `docs/FALSIFICATION.md`:

```
{{commands.v2}}
```

v1 GPT-2, the command in `docs/RESULTS.md`. `--n-facts` defaults to {{protocol.nFacts}}, which is the recorded run:

```
{{commands.v1}}
```

The random-weights control adds the harness flag `--random-weights`:

```
{{commands.v1Random}}
```

The exploratory suite, separate from the v2 verdict:

```
{{commands.exploratory}}
```

Nothing on this page is computed live. The tables read `data/results.json`.
