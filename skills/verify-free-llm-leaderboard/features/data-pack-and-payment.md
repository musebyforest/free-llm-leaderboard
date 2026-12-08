# Data pack and payment

## Sub-features
- $5 data pack offer (zip with methodology + license README in `data-pack/`).
- Base USDC receiving address `0x344fefD1826E8BD9794325D16209Ce622F3C4011`
  shown on the page.

## How to get to it (user POV)
Scroll the page: the $5 offer text and the Base address are in the body copy;
the pack zip ships in the repo's `data-pack/` directory.

## Driving it with Playwright
Assert body text contains `$5` and the full Base address. Doctor validates
the zip locally (`zipfile.testzip()` is None) and the address in raw HTML.

## Gotchas
- The address is a public receiving address only; never let a verification
  run "test" payment. Reachability of the offer text is the proof.
- Do not confuse this address with the MoltJobs platform custodial wallet.
- Affiliate placeholder links (`href="#"`) are intentional until program
  approvals land; a bare `#` href is not a broken-link failure here.
