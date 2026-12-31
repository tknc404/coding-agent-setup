---
name: vault
description: Look up or save what is written in the vault, a local folder of notes. Use first for any question about past decisions, projects, people's requests or how something was done before, and to save or update a note.
---

The files are the truth. The search index is a copy that rebuilds itself from them, so never write to it. One command returns the passages themselves, each with its file, page or section, and date:

`python3 SETUP/vault/graph.py find WORDS --vault "PATH TO VAULT"`

1. **Ask in the document's words.** Keep the topic words and add 6 to 12 the document itself would use (formal terms, synonyms, official names). Any word counts, so extra ones cost nothing. Several questions: run the commands together.
2. **Answer from the passage.** Stop once it holds the answer. Miss: try once more with other words, then open the file it names. Still nothing: say "not on file". Never fill the gap from memory. If only the second search found it, add a line `Also called: <the words the person used>` under that section of the note.
3. **Say where and when.** Name the file, page and date: the date the text gives, else the file's own, which is when it was last edited. Newer beats older; a policy or signed document beats a note about it. Say what the file leaves open.
4. **How two things connect.** `python3 SETUP/vault/graph.py about "A + B" --vault "PATH"` lists the files that hold both. It is a lead, not proof.
5. **Then check it still holds.** For code or anything live, the vault says what was true on that date; the system says what is true now.

To count, list or filter, use SQL, read only: `python3 SETUP/vault/graph.py sql "SELECT path, place FROM parts WHERE parts MATCH 'budget' LIMIT 10" --vault "PATH"`. Run `graph.py` alone to see the tables. If it says there is no folder at that path, stop and say so; never start a second vault.

**To save or change something**, edit the files with your normal tools. The next search sees it.
1. Search first. If a note already covers the subject, update that one; otherwise add one note, named for its subject, in the folder where similar notes are.
2. Read the note again just before you change it, and change only the lines you mean to.
3. Replace the outdated fact and give the new one its date. If why it changed matters, keep the old one on a line that says it was replaced.
4. Never save passwords, keys or ID, card or account numbers. Delete, move or rename a note only when asked.
