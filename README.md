# Business Picks

A small website with a weekly list of five small online businesses for sale. Each pick has the owner's own notes.

## What it is
- Five picks each week, from TrustMRR. TrustMRR is a marketplace where small online businesses are sold.
- Each pick has our own notes and affiliate links. An affiliate link may pay us a fee if someone uses it.
- We may earn a 1.5% referral fee from TrustMRR when a referred buyer closes a deal.
- This is not advice. We do not promise any income.

## What is in the repo
A repo (repository) is the project folder, stored on GitHub.
- picks: one ready Markdown file per week, named picks-YYYY-MM-DD.md. Markdown is a simple text format.
- build.py: a Python script that turns the picks into web pages. Python is the programming language it uses.
- docs: the built web pages that the site shows.
- tests: automatic checks that the build works.

## Each week
1. Copy the reviewed, ready file into picks.
2. Run: python3 -I build.py
3. Run: python3 -I -m unittest discover -s tests
4. Commit and push. Commit saves the change. Push sends it to GitHub.

The -I flag runs Python in a safe, isolated mode.

## Live site
- The site is public at https://mboza0324.github.io/business-picks/
- GitHub Pages (GitHub's free hosting for web pages) serves the docs folder of the main branch.
- Every push of a new reviewed week updates the live site within a few minutes.
- To take the site down, turn off GitHub Pages in the repo settings, or make the repo private again.

## Rules
- Only the five weekly picks, with our own notes. TrustMRR does not allow copying listings in bulk.
- Every page shows the affiliate notice, which explains the possible referral fee.
- No advice and no income promises.
- No trackers, cookies or scripts.
