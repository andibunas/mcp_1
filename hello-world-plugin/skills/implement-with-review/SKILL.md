---
name: implement-with-review
description: Implements code from written requirements, then has an independent reviewer check it against those requirements. Use when the user asks for code that must meet a stated spec and should be reviewed before it is accepted.
---

# Implement with independent review

Use this skill when the user gives requirements and asks for code that must meet them. The reviewer checks the code against the requirements only. It never sees your implementation notes, so do not include them.

## Steps

1. **Collect the requirements.** Take them from the user's message. If they are missing or unclear, ask the user for them before you write any code.
2. **Write the code.** Keep your reasoning and implementation notes to yourself. Save the code to files and note the file paths.
3. **Call the reviewer.** Use the Agent tool with:
   - `subagent_type`: `code-reviewer`
   - foreground (do not run it in the background)
   - a task message in exactly this form:

     ```
     REQUIREMENTS:
     <the requirements, copied word for word from the user>

     FILES:
     - <path of each file you wrote or changed>
     ```

   Do not add anything else to the task message: no summary of your work, no design choices, no reasoning.
4. **Read the verdict.** The reviewer's last line is `VERDICT: PASS` or `VERDICT: FAIL`.
   - If the line is missing, the review did not finish. Treat that as a failure and ask the user what to do.
5. **On PASS**, tell the user the code passed independent review and list the files.
6. **On FAIL**, use AskUserQuestion to show the reviewer's findings and ask: "Should I change the code to fix these?"
   - If yes: fix the code, then go back to step 3. Allow at most two fix rounds. If the review still fails after two rounds, report the remaining findings to the user and stop.
   - If no: stop and report the findings. Do not change the code.

Never change the code on a FAIL without the user's yes.
