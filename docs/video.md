# Local video generation research

Video trials Wan2.1/2.2, LingBot, HunyuanVideo1.5, LTX-2.3. LTX distilled Q2_K two-stage verified 1024x64033f,768x51265f,640x384121f at24fps, but quality not useful to user. Q3_K_S failed memory; warm DGL jobs unreliable. Defer video; do not restart research without user request.

| Family | Recorded disposition |
|---|---|
| Wan 2.1 / 2.2 | Experimental trials completed; not selected |
| LingBot | Experimental trials completed; not selected |
| HunyuanVideo 1.5 | Experimental trials completed; not selected |
| LTX-2.3 distilled Q2_K | Two-stage generation verified at the sizes below; output quality inadequate for the intended use |
| LTX-2.3 Q3_K_S | Failed memory gate; not selected |

At 24 fps, verified Q2_K runs included 1024×640 / 33 frames, 768×512 / 65 frames and 640×384 / 121 frames. These are generation feasibility findings, not proof of sustained reliable video service. Warm DGL workflow trials were unreliable. Logs and result videos remain separate from Git; the exact file names can be found in the [evidence register](../benchmarks/evidence.md).

Decision: no more video benchmarking unless requested or a materially different candidate emerges. Do not infer acceptable quality from successful generation. Image generation and upscaling remain accepted separate workloads. Native video *understanding* via the language model is a different capability and has not been established.
