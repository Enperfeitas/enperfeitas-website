# Legal, privacy and accessibility check of enperfeitas.com, 11 December 2026

Plain-language results. **This is a careful check, not legal advice.** For a one-off review by a professional, Företagarna (if you are a member) or a business lawyer can read the four policy pages in under an hour.

**Where the changes are:** in `build.py`, `css/style.css` and the new `fonts/` folder. **None of it is live yet.** See "How to publish" at the end.

---

## 1. What I changed (done, waiting to be published)

### Privacy and cookies

- **The privacy policy is rewritten.** The old text was a generic template. It described things your site doesn't do:
  - user accounts
  - "internal analytics"
  - "third parties may use tracking for analytics and advertising"

  A policy that describes data handling that doesn't happen is itself a risk. The new text describes only what really happens, section by section:
  - when someone writes to you, and how Gmail sorting works
  - buying and booking (Stripe, Zettle, Understory, Acuity, Bokio)
  - the newsletter (Substack)
  - bidding rounds
  - reviews
  - visiting the site
  - which services handle data, and transfers outside the EU
  - visitors' rights, and the right to complain to IMY (the Swedish data protection authority)
  - children

  The old text is kept, switched off, in build.py until you approve the new one.
- **New Cookie Policy page** (`cookie-policy.html`). Your site sets no cookies and has no tracking, so **no cookie banner is needed** (see section 3). The page lists the three things some pages remember in the visitor's own browser, and why.
- **Google Fonts now come from your own site.** Every page used to load the fonts from Google, which sends each visitor's IP address to Google without asking. A German court (Munich, January 2022) ordered a website owner to pay a visitor damages for exactly this. The same Roboto and Roboto Slab files (open licences included) now sit in `fonts/`.
- **The newsletter sign-up box** (Substack) now loads only after a click on "Show the sign-up box", with a short note that Substack may set its own cookies. Before, it loaded for every visitor and could set Substack cookies without consent.

### Consent on forms

| Form | What it does with the data | What was added |
|---|---|---|
| Contact | opens the visitor's own email program | a required tick box: "I agree that Enperfeitas Studio uses my name, email and message to answer me, as described in the Privacy Policy" |
| Begin a commission (personalise) | opens the visitor's own email program | a privacy note on the "About you" step. A tick box would need a change to `js/personalise.js`, which is part of your unfinished Made for You work, so I left that file alone. |
| Design your own book | opens the visitor's own email program | a privacy note under the button |
| Join the next bidding round | saves the answer in your Google Sheet | already had a clear note and an explicit "Yes, include me" button: nothing to change |
| Newsletter | handled by Substack | the click-to-load note above |

**Why a tick box isn't the main legal ground:** for answering a message, the legal basis is "answering a request", not consent. The tick box is still there as you asked. The privacy policy names the right basis for each purpose.

### Business details (required by the e-commerce act, e-handelslagen)

- **Every page's footer** now shows: Enperfeitas Studio · Gudmundrågatan 10, 162 43 Vällingby, Sweden · VAT no. SE920423738301 · email.
- **Links to "Cookies" and "Accessibility"** were added to the footer.
- **The terms and refund pages** said "Organisation number SE920423738301". A number in that form is a **VAT number**, so it now says "VAT no.".

### Terms of service: new sections

- **Bidding rounds:** an online bidding round is **not** a public auction under Swedish law, so the 14-day right of withdrawal applies to finished pieces won in a round. Your bidding page already said so; the terms now agree.
- **Tools and product safety:** awls, needles and knives are sharp. Since December 2024, EU product-safety rules (GPSR) say the shop must name the maker and seller, with an address, plus basic safety information. The same line was added under the shop.
- **Reviews:** since 2022, Swedish marketing law requires you to say whether and how you check that reviews come from real customers. A sentence was added, but **it's only true if you confirm it** (question 2).
- **Copyright:** photos, illustrations and designs belong to the studio unless another creator is named.

### Claims that couldn't be backed up (softened)

| Before | After |
|---|---|
| "A wedding guest book from a chain store will last five years before the spine splits. A Heritage Edition will be on a shelf in fifty years" | "sewn by hand and bound to be kept, so it can stay on the shelf for years" |
| "Museum-quality preservation" | "Built to protect" |
| "a completed, heirloom-quality creation" (beginner workshop) | "a finished book of your own" |
| "bound to outlast everything else from that day" | "bound by hand to be kept" |

The first one is the most important to change. It compared you with competitors using numbers that can't be proven.

**Not changed yet:** "archival techniques", "archival materials" and "archival construction" (question 5).

### Accessibility (WCAG 2.1 AA)

I scanned 28 pages.

**Already good:**
- every image has a description
- every page has a language set
- no unlabelled buttons
- colour contrast is fine

**Fixed:**
- **A "Skip to content" link** on every page, and a `<main>` landmark, so keyboard and screen-reader users can jump past the menu.
- **A visible focus outline** on every link, button and field. The contact form used to hide its outline.
- **Links that open a new tab now say so** to screen readers. About 3 to 8 per page didn't.
- **Footer headings** jumped from h1/h2 straight to h4. They're now h2 and look the same.
- **The smallest text** went from 11 px to 12 px.
- **Box Maker and Booklet Imposition** had no page heading. Each now has one for screen readers.
- **New Accessibility page** (`accessibility.html`): what was done, the known limits, and how to report a problem.

**Still open:**
- **Booklet Imposition:** 5 fields (sheet size, margins, page-number tick boxes) have no labels. The tool is a compiled bundle; the fix belongs in `tools/imposition/` and needs that tool rebuilt.
- **Legal position:** the new EU accessibility rules (the Swedish accessibility act, Lag 2023:254) **don't apply to you as a micro-business**: fewer than 10 people and less than €2 million a year. So this is good practice, not a legal duty.

---

## 2. Your answers (11 Dec 2026)

1. **Restructure:** not ready. Only the legal fixes are published, using a separate build (`Build to check folder.bat`) and a script that moves just those parts into the live pages.
2. **Reviews:** all real, and their names may be shown. They stay as they are.
3. **Photos of people:** they agreed to the photos being taken. To be fully safe, from now on also say at the workshop that photos may go on the website and Instagram, and leave out anyone who says no.
4. **Photos:** you took them all. Nothing to do.
5. **Materials:** acid-free, not archival. "Archival" has been replaced by "acid-free" in all four places.
6. **AI sentence:** kept (see the reply in chat).
7. **Keeping emails:** 24 months, with a clean-up once a year in January.
8. **Pixel Binding:** you may make and sell, not teach. The website doesn't mention Pixel Binding today. Never list it as a workshop or a tutorial.
9. **VAT number:** stays in the footer.

## 2b. The original questions

1. **The unfinished "Made for You" restructure.** It is in build.py but not published. Rebuilding the site publishes everything in build.py together: the new menu, the Made for You hub, personalise.html and these legal fixes. Is the restructure ready to go live? If not, I can publish only the legal fixes by changing the finished pages directly.
2. **The 7 reviews on the home page** are from Jonathan Ferland, Gustav Sjö, Anna Pehrsson, Tobias Jensen, Malin Chapo, Inger Larsson and Ankie Glas.
   - Are all seven real customers who wrote these words? Any you can't confirm should come down. **Fake or unverifiable reviews are banned** under Swedish marketing law.
   - Do you have their permission to show their full names? If not, I'll show first name and initial (for example "Anna P.").
   - How did they reach you: the old Squarespace shop reviews, email, Understory? The terms sentence needs to say it truthfully.
3. **Photos with recognisable people,** for example the team-building group and the person holding a book. Did those people agree to be on the website? A face is personal data. Any photo without permission should be replaced or cropped.
4. **Who took the photos?** Many came from your old Squarespace site, including a product shoot ("Products Images Nov 24"). If a photographer took them, check that your agreement allows use on the website and in the shop. If you took them all yourself, nothing to do.
5. **"Archival" materials and construction.** Do you really use acid-free or archival-grade board, paper and adhesives for those pieces? If yes, keep the word. If not sure, I'll change it to "materials chosen to last".
6. **The sentence about AI** in the privacy policy says you sometimes use Claude to help draft replies to emails. That's what your studio assistant does, and disclosing it keeps the policy accurate. Keep it?
7. **How long to keep emails:** the policy proposes up to 24 months after the last contact for enquiries that never became an order. Is that okay, or do you prefer 12 months?
8. **Pixel Binding:** the site credits Benjamin Elbel. Do you have his agreement to sell or teach pieces made with his technique? Crediting him is good, but credit isn't the same as permission.
9. **The VAT number in the footer** is required by law. For a sole trader it contains your personal identity number. If you would rather not show it, the only alternative is a company form with its own organisation number (for example an AB). Nothing to do unless that bothers you.

---

## 3. Do you need a cookie banner? No

Under the Swedish Electronic Communications Act (LEK, chapter 9, section 28), consent is needed only for storage that isn't **strictly necessary** for something the visitor asked for. After these changes, your site has:

- **no cookies**
- **no analytics, advertising or tracking pixels**
- **no outside content loading by itself** (the fonts are local, Substack loads on a click)
- **only browser storage** for the commission answers, the bidding code and the dismissed support note

The first two are necessary for a feature the visitor is using. The support note's "when was it last shown" is the closest to a preference, but it's low risk and is listed on the Cookie Policy page.

**This changes the day you add any of these:**
- Google Analytics, Meta Pixel, Hotjar or similar
- an embedded YouTube or Instagram video
- a Google Map

Then a consent banner is needed **before** they load. Tell me first and I'll set it up properly.

---

## 4. Laws that apply where you operate

| Law | What it means for you | Status |
|---|---|---|
| **GDPR** and the Swedish Data Protection Act | Lawful, open handling of personal data; visitors' rights | New privacy policy (questions 3, 6, 7) |
| **LEK 2022:482**, chapter 9, section 28 | Cookies and browser storage | No banner needed (section 3) |
| **E-handelslagen 2002:562** | Company name, address, email and VAT number easy to find | Footer on every page |
| **Distansavtalslagen 2005:59** | 14-day withdrawal; exceptions for custom-made items, delivered downloads and dated leisure activities | Refund page already correct; bidding rounds added |
| **Konsumentköplagen 2022:260** | 3-year complaint period for faulty goods | Already on the refund page |
| **Konsumenttjänstlagen 1985:716** | Bespoke work done on a customer's own material | Covered by "Bespoke work" in the terms |
| **Prisinformationslagen 2004:347** | Prices to consumers include VAT | Shop says "Prices include VAT" |
| **Marknadsföringslagen 2008:486** (with the EU Omnibus rules) | No unprovable claims; say how reviews are checked; no fake reviews | Claims softened; reviews (question 2) |
| **Upphovsrättslagen 1960:729** | Copyright of photos, texts and techniques | Questions 4 and 8 |
| **GPSR, EU 2023/988** | Product safety for tools sold to consumers; maker's details on the listing and the product | Shop line added; also put your name and address on the packaging or the product itself |
| **Bokföringslagen 1999:1078** | Keep accounting records for 7 years | In the privacy policy |
| **Lag 2023:254** (accessibility) | Doesn't apply to micro-businesses | Done anyway as good practice |
| **UK GDPR, US state privacy laws** | You ship to the UK and the US | The EU-level policy covers small sellers in practice; nothing extra needed at your size |

---

## 5. Other risks worth knowing about (not website text)

- **Insurance.** Workshops use knives, awls and glue, and people rent your studio. Check that you have **liability insurance (ansvarsförsäkring)** covering teaching and renting the space.
- **Studio membership.** Monthly memberships need clear terms on how to cancel (notice period, how to tell you). I couldn't find them on the site. Add one line on the membership page once you've decided.
- **Gift cards (Understory).** The Swedish Consumer Agency considers that gift cards should normally be valid for at least one year. Check what Understory sets.
- **Workshop space rental.** Renters run their own events in your studio. A short written agreement (damage, insurance, cleaning, cancellation) protects you. The site already describes an application step.
- **The old Squarespace image links in build.py** are only notes about where each image came from. Nothing loads from Squarespace any more. No risk.

---

## 6. How to publish (after you answer question 1)

1. Run the build once yourself. My tools aren't allowed to run build.py, because the file contains your email address.
2. Copy the new pages from `dist` to the main folder.
3. Commit and push in GitHub Desktop.

I'll give you the exact commands when you're ready.

**After it is live,** I'll add a "legal and accessibility checklist" section to the site-rebuild-fidelity-ux skill, as you asked, so every future site gets the same check.
