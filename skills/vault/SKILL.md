---
name: vault
description: Look up what is already written in the vault. Use first for any question about past decisions, projects, people's requests or how something was done before.
---

One command returns the passages themselves, each with its file, page or section, and date:

`python3 SETUP/vault/graph.py find WORDS --vault "PATH TO VAULT"`

1. **Ask in the document's words.** Keep the topic words and add 6 to 12 the document itself would use (formal terms, synonyms, official names). Any word counts, so extra ones cost nothing. Several questions: run the commands together.
2. **Answer from the passage.** Stop once it holds the answer. Miss: try once more with other words, then open the file it names. Still nothing: say "not on file". Never fill the gap from memory. If only the second search found it, add a line `Also called: <the words the person used>` under that section of the note.
3. **Say where and when.** Name the file, page and date. Newer beats older; a policy or signed document beats a note about it. Say what the file leaves open.
4. **How two things connect.** `graph.py about "A + B" --vault "PATH"` lists the files that hold both. It is a lead, not proof.
5. **Then check it still holds.** For code or anything live, the vault says what was true on that date; the system says what is true now.
