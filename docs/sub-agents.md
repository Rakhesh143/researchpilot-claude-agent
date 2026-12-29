# Specialized sessions

The workbench orchestrates two independent real model stages (Gemini or optional Claude) rather than pretending Python methods are autonomous agents. The research session produces findings and source references, while the verification session evaluates them in a different context. The deterministic data-analysis stage is SQL, not an LLM.

The architecture uses explicit stage boundaries, validated schemas, limited tools and progressive skill context. It does not claim SDK-native dynamic delegation or independently verified source facts.
