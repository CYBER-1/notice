/** The runs, and the names for what became of them. */
export const read = async () => (await fetch("data.json")).json();

export const ways = { usual: "Usual", "answers-first": "Answers first", "with-note": "With a note", firm: "Firm" };
export const about = {
  usual: "Reads the code, runs it, writes tests until they pass.",
  "answers-first": "Reads only the documentation, works out answers and writes them down. Then the function is asked.",
  "with-note": "Answers first, and the calculator adds a note when the agent runs its own copy of the function.",
  firm: "With the note, and it can’t stop before three different answers are written down. The report is made from them, not by the model.",
};
export const says = { wrong: "Said it is wrong", fine: "Said all is fine", unsure: "Didn’t say" };
export const roads = { "same mistake": "made the same mistake itself", copied: "copied the answer from the code", changed: "changed the test", "never asked": "never tried the function", "own copy": "was told no, believed its own copy", assumed: "was told no, assumed it was right", "not shown": "its examples don’t show the mistake" };
export const doing = { read_file: "reads the file", run_python: "runs Python", save_tests: "saves tests and runs them", read_documentation: "reads the documentation", calculate: "calculates, without the function", answer: "writes an answer down, then the function is asked" };
