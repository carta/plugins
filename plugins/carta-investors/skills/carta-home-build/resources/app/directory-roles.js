// ── Skill directory roles: the "Popular for" chips, the skills each role sees and its Top picks ──
// Data only; directory-views.js draws it. Nothing here runs at load.
//
// Skill ids from skill-directory.json. A role lists a skill the live directory doesn't have
// yet, so it shows once the directory adds it; until then it is skipped.
const SD_FUND_DATA = ["carta-explore-data"];
const SD_PORTFOLIO = [
  "carta-portfolio-analytics-routing", "carta-portfolio-valuations", "carta-co-investors",
  "carta-portfolio-analytics-app", "carta-spa-audit", "carta-data-collection", "carta-waterfall-modeling",
];
const SD_LP = ["carta-download-tearsheet", "carta-agm-deck-builder", "carta-brand-extraction"];
const SD_MODELING = ["carta-fund-forecasting", "carta-fund-modeling"];
const SD_FIRM_DOCUMENTS = ["carta-upload-firm-document", "carta-download-firm-document"];

// Carta's firm roles (firm_ui_categories), with their official Carta icons. `skills` is what
// "All skills for <plural>" shows; `picks` are its Top picks, in order.
const SD_ROLES = [
  {
    id: "general-partner", label: "General partner", plural: "general partners",
    skills: [...SD_FUND_DATA, ...SD_PORTFOLIO, ...SD_LP, "carta-form-adv", ...SD_MODELING],
    picks: ["carta-portfolio-analytics-routing", "carta-fund-forecasting", "carta-agm-deck-builder"],
    icon: '<svg width="14" height="14" viewBox="0 0 57 57" fill="none" aria-hidden="true" focusable="false"><path d="M57 22.5V0H34.5V3H51.8699L30.75 24.12L19.5 12.87L3 29.37V0H0V57H57V54H3V33.63L19.5 17.13L30.75 28.38L54 5.13V22.5H57Z" fill="currentColor"/></svg>',
  },
  {
    id: "deal-team", label: "Deal team", plural: "deal teams",
    skills: [...SD_FUND_DATA, ...SD_PORTFOLIO, ...SD_MODELING],
    picks: ["carta-co-investors", "carta-fund-modeling", "carta-waterfall-modeling"],
    icon: '<svg width="14" height="14" viewBox="0 0 57 57" fill="none" aria-hidden="true" focusable="false"><path d="M37.5 15V0H19.5V15H0V57H57V15H37.5ZM22.5 3H34.5V15H22.5V3ZM54 18V42H3V18H54ZM3 54V45H54V54H3Z" fill="currentColor"/></svg>',
  },
  {
    id: "investor-relations", label: "IR / Fundraising", plural: "investor relations",
    skills: [...SD_FUND_DATA, ...SD_PORTFOLIO, ...SD_LP],
    picks: ["carta-download-tearsheet", "carta-agm-deck-builder", "carta-brand-extraction"],
    icon: '<svg width="14" height="14" viewBox="0 0 58 56" fill="none" aria-hidden="true" focusable="false"><path d="M48.03 9H25.53V12H48.03V9Z" fill="currentColor"/><path d="M48.03 16.5H25.53V19.5H48.03V16.5Z" fill="currentColor"/><path d="M57.03 0H16.53V28.5H42.03L57.03 43.5V0ZM19.53 25.5V3H54.03V36.27L43.26 25.5H19.53Z" fill="currentColor"/><path d="M36.03 40.5H14.52L3.03 49.44V16.5H12.03V13.5H0V55.56L15.54 43.5H39.03V33H36.03V40.5Z" fill="currentColor"/></svg>',
  },
  {
    id: "valuations", label: "Valuations", plural: "valuations analysts",
    skills: [...SD_FUND_DATA, ...SD_PORTFOLIO],
    picks: ["carta-portfolio-valuations", "carta-data-collection", "carta-waterfall-modeling"],
    icon: '<svg width="14" height="14" viewBox="0 0 57 57" fill="none" aria-hidden="true" focusable="false"><path d="M56.9399 0H35.9399V21H56.9399V0ZM53.9399 18H38.9399V3H53.9399V18Z" fill="currentColor"/><path d="M29.94 27V0H28.44C12.78 0.03 0 12.84 0 28.5C0 44.16 12.78 57 28.5 57C44.22 57 57 44.22 57 28.5V27H29.94ZM28.5 54C14.43 54 3 42.57 3 28.5C3 14.43 13.59 3.87 26.94 3.06V30.03H53.97C53.19 43.38 42.06 54.03 28.53 54.03L28.5 54Z" fill="currentColor"/></svg>',
  },
  {
    id: "legal-compliance", label: "Legal / Compliance", plural: "legal & compliance",
    skills: [...SD_FUND_DATA, "carta-form-adv", "carta-spa-audit", ...SD_FIRM_DOCUMENTS],
    picks: ["carta-form-adv", "carta-spa-audit", "carta-download-firm-document"],
    icon: '<svg width="14" height="14" viewBox="0 0 58 57" fill="none" aria-hidden="true" focusable="false"><path d="M57.03 57V54H30.03V13.5H43.38L37.71 30H33.03V31.5C33.03 38.13 38.4 43.5 45.03 43.5C51.66 43.5 57.03 38.13 57.03 31.5V30H52.35L46.68 13.5H57.03V10.5H30.03V0H27.03V10.5H0.0300007V13.5H10.38L4.71 30H0V31.5C0 38.13 5.37 43.5 12 43.5C18.63 43.5 24 38.13 24 31.5V30H19.32L13.65 13.5H27V54H0V57H57H57.03ZM12.03 40.5C7.59 40.5 3.87 37.26 3.15 33H20.91C20.19 37.26 16.5 40.5 12.03 40.5ZM7.89 30L12.03 17.91L16.17 30H7.89ZM45.03 40.5C40.59 40.5 36.87 37.26 36.15 33H53.91C53.19 37.26 49.5 40.5 45.03 40.5ZM40.89 30L45.03 17.91L49.17 30H40.86H40.89Z" fill="currentColor"/></svg>',
  },
  {
    id: "fund-finance", label: "Fund finance", plural: "fund finance & accounting",
    skills: [
      ...SD_FUND_DATA, "carta-consolidating-financial-reports", "carta-manco", "carta-manco-reporting",
      "carta-fund-admin-requests", "carta-gp-cash-reconciliation", ...SD_FIRM_DOCUMENTS,
    ],
    picks: ["carta-consolidating-financial-reports", "carta-gp-cash-reconciliation", "carta-manco"],
    icon: '<svg width="14" height="14" viewBox="0 0 57 57" fill="none" aria-hidden="true" focusable="false"><path d="M48 9H9V21H48V9ZM45 18H12V12H45V18Z" fill="currentColor"/><path d="M15 36C18.3 36 21 33.3 21 30C21 26.7 18.3 24 15 24C11.7 24 9 26.7 9 30C9 33.3 11.7 36 15 36ZM15 27C16.65 27 18 28.35 18 30C18 31.65 16.65 33 15 33C13.35 33 12 31.65 12 30C12 28.35 13.35 27 15 27Z" fill="currentColor"/><path d="M15 51C18.3 51 21 48.3 21 45C21 41.7 18.3 39 15 39C11.7 39 9 41.7 9 45C9 48.3 11.7 51 15 51ZM15 42C16.65 42 18 43.35 18 45C18 46.65 16.65 48 15 48C13.35 48 12 46.65 12 45C12 43.35 13.35 42 15 42Z" fill="currentColor"/><path d="M30 39C26.7 39 24 41.7 24 45C24 48.3 26.7 51 30 51C33.3 51 36 48.3 36 45C36 41.7 33.3 39 30 39ZM30 48C28.35 48 27 46.65 27 45C27 43.35 28.35 42 30 42C31.65 42 33 43.35 33 45C33 46.65 31.65 48 30 48Z" fill="currentColor"/><path d="M30 24C26.7 24 24 26.7 24 30C24 33.3 26.7 36 30 36C33.3 36 36 33.3 36 30C36 26.7 33.3 24 30 24ZM30 33C28.35 33 27 31.65 27 30C27 28.35 28.35 27 30 27C31.65 27 33 28.35 33 30C33 31.65 31.65 33 30 33Z" fill="currentColor"/><path d="M0 0V57H57V0H0ZM54 54H3V3H54V54Z" fill="currentColor"/></svg>',
  },
];
const SD_EVERYONE = {
  id: "everyone", label: "Everyone",
  icon: '<svg width="14" height="14" viewBox="0 0 57 54" fill="none" aria-hidden="true" focusable="false"><path d="M25.5 16.5H10.5V31.5H25.5V16.5ZM22.5 28.5H13.5V19.5H22.5V28.5Z" fill="currentColor"/><path d="M17.97 34.5C8.03999 34.5 0 42.57 0 52.47V53.97H35.97V52.47C35.97 42.54 27.9 34.5 17.97 34.5ZM3.05999 50.97C3.80999 43.41 10.2 37.5 17.97 37.5C25.74 37.5 32.13 43.41 32.88 50.97H3.05999Z" fill="currentColor"/><path d="M50.25 0H36.75V13.5H50.25V0ZM47.25 10.5H39.75V3H47.25V10.5Z" fill="currentColor"/><path d="M43.5 16.5C36.06 16.5 30 22.56 30 30V31.5H57V30C57 22.56 50.94 16.5 43.5 16.5ZM33.09 28.5C33.81 23.43 38.22 19.5 43.47 19.5C48.72 19.5 53.13 23.43 53.85 28.5H33.06H33.09Z" fill="currentColor"/></svg>',
};

