# Use a pinned local encoder for the matching experiment

Under the P0 design, catalogs stay on the machine. The M01 trial showed that the selected multilingual encoder loads offline and computes a finite 500-by-500 matrix on the demo CPU. Retain it for development alongside a lexical baseline. Lexical scoring alone has lower startup cost. Hosted embeddings introduce external data transfer. A vector database adds operational cost at this scale.

The first process incurred substantial import and model-load time. Prewarming is appropriate for the eventual demo if startup cost is disclosed. The sealed held-out comparison in M06 determines whether the model adds reviewable true pairs. Revisit the choice if compute limits, input lengths or the incremental recovery gate fail. [Measured trial](../evidence/M01/cpu-trial.json)
