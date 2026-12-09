/** Fatal setup problem (missing key, missing package). main.ts prints the message and exits 1. */
export class HarnessExit extends Error {
  constructor(message: string) {
    super(message);
    this.name = "HarnessExit";
  }
}
