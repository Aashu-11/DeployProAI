# Your interview checklist

Eight questions an interviewer is likely to ask about a project like this. At the end of each module, fill in the rows that module covers, **from your own build**: the file that does it, what you saw in a done check, and one number from the steps under a reply or from LangSmith. By the end of Module 6, this page is your script.

Page 01 copies this file into your `FinnacleDesk` project; fill it in there. Git saves it with your work, and the starters never overwrite it.

Some answers come from what **you** built, and some from the full FinnacleDesk your facilitator shows. Say which is which: "I built the claims tool; the full version adds an allow-list of tools" is a strong, honest answer.

| # | The question                                                         | Modules that give you the answer | What to point to                                                                                                                                       |
| - | -------------------------------------------------------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1 | Walk me through your architecture. Why this many parts?              | 1, 3a, 3b, 6                     | The chat page, the server, `handle()`, the agent and its tools; what you would not add, and why                                                      |
| 2 | How do you know the AI's answer is right?                            | 2, 6                             | The rule ID quoted from the search; the code that removes a made-up rule ID; your evals                                                                |
| 3 | What is the agent not allowed to do, and how is that enforced?       | 3a, 3b, 4, 5                     | The claims tool with no employee-ID input; the refusal before any AI call; the 4-call limit; the code deciding the claim; the manager's approval       |
| 4 | What happens when the model's API fails or limits you?               | 1                                | Three tries with a growing wait, then an apology; the Wi-Fi done check                                                                                 |
| 5 | What data goes to the model, and should it?                          | 1, 3a                            | Made-up data only; keys in `.env`; the asker never taken from the message                                                                            |
| 6 | Which data structure or algorithm does your system rely on, and why? | 2, 3b, 4, 5                      | See the table below                                                                                                                                    |
| 7 | What does one answer cost, and how slow is it?                       | 1 to 4, 6                        | The tokens and seconds under a reply; the cost in LangSmith; why Module 3b needs two or three AI calls; the cost and latency lines in your eval report |
| 8 | What did you build, and how did you work?                            | All                              | Your Git tags; the piece you built in each module and what was given; Kiro's notes in `guide-history`; one Kiro recommendation you rejected, and why |

## The data structures and algorithms in your build (question 6)

| Module | Where               | What it is                                                             | Why it matters                                                    |
| ------ | ------------------- | ---------------------------------------------------------------------- | ----------------------------------------------------------------- |
| 1      | The retries         | A wait that doubles each time (exponential backoff)                    | Gives a busy service room to recover                              |
| 2      | The handbook search | Vectors compared by similarity; the best k kept (top-k)                | Finds meaning, not matching words                                 |
| 2      | The rule-ID check   | A set of the IDs the search returned                                   | Membership is checked in one step, however many rules there are   |
| 3b     | The agent           | A graph: a model step, a tool step, and an edge that checks the limits | The path is fixed and testable; it can't loop forever             |
| 3b     | The guard           | A pattern match on staff IDs, before any AI call                       | No wording can reach the model with someone else's ID             |
| 4      | The rule card       | A decision table, read from a file                                     | A limit changes without a code change                             |
| 4      | The duplicate check | A set of (vendor, date) pairs from the employee's earlier claims       | Each duplicate check is one lookup, however many claims there are |
| 5      | The claim's life    | A state machine: waiting, then approved or rejected                    | No claim can skip a step or go back                               |
| 5      | Exactly once        | One conditional update, with a signature (a hash) on the link          | The first click wins; a changed link is refused                   |

## Your notes

For each question, write two or three sentences in your own words, with one real number or file name from your build.

1. We are using chat page to render the interface and also the server in order to ensure that the entire user query is properly taken referenced through the provided input rules and then proper grounded output is retrieved and providied to user. Then in Module 3a we added an MCP server for tools, where we read the CSV and givesback only the claims of the person who is currently asking. We kept it separate because the AI can ask to use the tool but it cannot directly choose whose private data to see. In Module 3b we connected the AI and tools through an agent, so it can first understand the question, use a tool if needed and then give the final answer. Keeping these as separate parts also makes the complete flow easier to control and check.
2. We know the AI answer is right because in every answer we are able to see the rule id from where its fetched and also the search index rate built on interface
3. The agent is not allowed to enter or choose any employee ID while using the claims tool. The  tool takes no input and gets the actual asker ID from the request , and if the asker ID is missing then it directly gives an error. In Module 3b we also check the message before sending it to the AI or any tool. If a person asks for another employee's ID then it is directly refused, and we also stop the agent after maximum 4 AI calls so it cannot keep running in a loop.
4. We use exponential backoff to ensure that proper retries are made and then if again not getting then proper error message is displayed
5. Data is basically the financial rules defined and put in the knowledge base which have been vectorized and stored in vector db and then answers are fetched by building index and properly searching through the vectorDB. In Module 3a, the model does not get to send an employee ID into the claims tool. The ID comes from the request , and the tool filters required stuff so only the current employee's claims are returned.
6. In Module 3b the agent works like a graph where it moves between the AI step and the tool step based on what is needed for the question. We also use pattern matching to find staff IDs in the message, which helps us stop requests for another employee before any AI or tool call happens.
7. A question which needs a tool normally uses one AI call to decide what information is required and another AI call to prepare the final answer after getting the result. We keep track of the tokens and seconds for every step, and there is a maximum limit of 4 AI calls to control both the cost and time.
8. In Module 3a I built the tool inside server file. I learnt how MCP tools work, how a no-input tool helps us keep employee data private, and then tested it using various employee records. In Module 3b I built the agent flow and the privacy check around it. I tested normal questions, own claim questions and requests for another employee, and also checked that all AI and tool steps come in the same order in which they happened.
