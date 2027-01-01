# How transformers support the two text tasks

## From text to a contextual representation

A tokenizer splits an input into vocabulary items, often subwords. A rare
name can span several pieces. The model looks up a learned embedding vector
for each token ID. Positional information distinguishes sequences containing
the same words in a different order. A BERT-style learned position vector
is added to each token embedding. Other architectures can encode relative
positions in the attention operation.

The ticket encoder truncates at 96 tokens, pads only to the longest item in
the batch and masks padding. The document service estimates prompt size
using cl100k_base. This encoding is a local proxy. The Gemini API supplies
authoritative consumption when metadata is available.

~~~mermaid
flowchart LR
    T[Ticket text] --> I[Tokenizer and positions]
    I --> E[DistilBERT encoder blocks]
    E --> H[First token representation]
    H --> C[Classification head]
    C --> L[Category logits]
    D[Sanitized document] --> P[System rules and two examples]
    P --> G[Gemini structured generation]
    G --> V[Local schema and quote checks]
    V --> S[Skill coverage for human review]
~~~

## Attention inside a block

For a sequence matrix $X$, one head forms queries $Q=XW_Q$, keys
$K=XW_K$ and values $V=XW_V$. A query describes what a position seeks.
Keys describe how to find other positions. Values carry the information
that can be combined. Scaled dot-product attention is

$$
\operatorname{Attention}(Q,K,V)=
\operatorname{softmax}\left(\frac{QK^\top}{\sqrt{d_k}}+M\right)V.
$$

Here $d_k$ is the key dimension. Scaling helps prevent large dot products
from saturating softmax. The mask $M$ suppresses unavailable positions.
Each row of weights mixes the available values. Multiple heads use
different projections and concatenate their results before an output
projection. A position-wise feed-forward network expands, applies a
nonlinearity and projects back. Residual connections and normalization
help gradients flow across the stack.

~~~mermaid
flowchart TD
    X[Position-aware vectors] --> Q[Queries]
    X --> K[Keys]
    X --> V[Values]
    Q --> W[Scaled query-key products]
    K --> W
    W --> A[Mask and row softmax]
    A --> B[Weighted sum of values]
    V --> B
    B --> H[Combine heads and project]
    H --> N[Residual and normalization]
    X --> N
    N --> F[Feed-forward network]
    F --> R[Residual and normalization]
    N --> R
~~~

## Encoder and generation tasks

A bidirectional encoder lets each real token attend to context on both
sides. BERT learns contextual representations through pretraining that
includes masked-token prediction. DistilBERT is a smaller student trained
with knowledge transferred from a larger teacher. Phase 3 fine-tuned a
classification head and the encoder. The best transformer achieved 93.33%
held-out accuracy. Logistic TF-IDF won validation and serves tickets.
The [ticket report](tickets.md) records why R14 remains partial.

An autoregressive decoder masks later tokens when predicting the next
token. Encoder-decoder designs add attention over encoder outputs.
Generative models can produce variable-length structured text by sampling
a succession of next tokens. This describes the general mechanism. The
application depends only on Gemini's public generation interface and
makes no assumption about proprietary layer counts or topology.

## Controls and evidence

Temperature rescales logits before sampling. Lower values concentrate
probability on likely continuations. Top-p restricts the candidate set
to a high-probability prefix whose cumulative mass reaches the threshold.
The [adapter](../app/llm/service.py) uses temperature 0.1, top-p 0.9 and
minimal thinking for the reviewed model. The [prompt](../app/llm/document.py)
gives two examples of full and partial coverage. Delimiters separate
instructions from the untrusted payload. JSON schema narrows the shape of
possible responses. A perfectly formatted answer can still hallucinate.

For example, quoting only “SQL” from “No SQL experience” would change the
meaning. The validator checks the surrounding clause and token boundaries,
checks skill membership against requested names and aliases, and verifies
explicit experience. It rejects inconsistent scores and unsupported fields.
A single bounded repair uses the original sanitized document without
replaying an untrusted model response. Human review remains necessary.

## Latency, context and cost

Context windows must accommodate system rules, example text, the document
and generated tokens. Full attention over $n$ input positions has $n^2$
pairwise scores per head. Longer inputs increase prefill work, and generating
more tokens adds sequential decoding steps. Extra examples can improve
consistency at the expense of prompt length. Repair consumes additional
latency and quota. Phase 4 bounds each request at 12,000 tokens across
attempts, with 1,536 output tokens per attempt by default. It serializes
generation, limits total time to 30 seconds and preserves uncertain
reservations. Only the owner's confirmed free project and the reviewed
model are enabled. Even at zero USD, input and output tokens matter.

See the [model capabilities and pricing](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite)
and Google's [structured output guide](https://ai.google.dev/gemini-api/docs/structured-output).
