# Example AI Policy Notes

Support automation should answer only from approved product policy documents. If the
retrieved evidence is missing, stale, or contradictory, the assistant should decline
to answer and escalate to a human support queue.

Every production answer should include trace metadata: model id, prompt version,
retrieval corpus version, input token count, output token count, latency, and whether
the answer used fallback behavior.

RAG evaluation should include ordinary questions, ambiguous questions, adversarial
requests, empty retrieval results, and permission-sensitive cases.

Citation quality and escalation behavior are release gates. If the retrieved
source cannot support a citation, the system should escalate instead of inventing
an answer.
