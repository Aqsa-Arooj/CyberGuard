// Phishing awareness content. All examples are made-up and use reserved ".example" domains.
export const topics = [
  {
    title: "Phishing emails",
    text: "Messages that pretend to be a bank, company or colleague to make you click or reply.",
    signs: ["Sender address does not match the company", "Generic greeting like 'Dear customer'", "Spelling and grammar errors", "Threats or deadlines"],
  },
  {
    title: "Fake login pages",
    text: "Pages that copy a real login form to steal your username and password.",
    signs: ["The address is not the real domain", "You arrived through an email link", "Page asks for extra details such as card numbers", "Odd layout or missing pages"],
  },
  {
    title: "Suspicious attachments",
    text: "Files that install malware or open a fake form when you open them.",
    signs: ["Unexpected invoice or delivery file", "Double extensions such as .pdf.exe", "Asks you to enable macros", "Password-protected zip from an unknown sender"],
  },
  {
    title: "Social engineering",
    text: "Using trust, fear or urgency to make you break normal safety rules.",
    signs: ["Pressure to act immediately", "Someone claims to be a boss or IT support", "Request for codes or passwords", "Too-good-to-be-true offers"],
  },
  {
    title: "Fake websites",
    text: "Look-alike shops or services that take your money or data.",
    signs: ["Slightly misspelled domain", "Prices far below normal", "No contact details or policies", "Only unusual payment methods accepted"],
  },
];

export const warningSigns = [
  "Urgency or threats (\"act now or lose access\")",
  "Sender address that looks almost right but is not",
  "Links whose real destination differs from the text",
  "Requests for passwords, codes or payment details",
  "Unexpected attachments",
  "Generic greetings and poor spelling",
  "Offers that are too good to be true",
];

export const safetyTips = [
  "Pause before you click. Read the sender address and the link.",
  "Type the website address yourself or use your saved bookmark.",
  "Hover over a link (do not click) to preview where it goes.",
  "Turn on multi-factor authentication on important accounts.",
  "Never share one-time codes or passwords with anyone.",
  "Keep your device and browser updated.",
  "Report suspicious messages to your IT team or email provider.",
];

export const examples = [
  {
    title: "Example 1: Fake account warning email",
    sample: [
      "From: \"Account Support\" <alerts@secure-acc0unt.example>",
      "Subject: URGENT: Your account will be suspended",
      "",
      "Dear customer,",
      "We noticed unusual activity. Verify your account within 24 hours",
      "or it will be permanently closed:",
      "[ Verify Now ]  (links to http://verify-session.example/login)",
    ],
    flags: [
      "Sender domain uses a zero instead of the letter o.",
      "Urgent deadline and a threat.",
      "Generic greeting, no real name.",
      "The link goes to a different, unrelated domain and does not use HTTPS.",
    ],
  },
  {
    title: "Example 2: Reading a fake login address",
    sample: ["https://login.mybank.com.verify-session.example/signin"],
    flags: [
      "Read the domain from the right, just before the first single slash: verify-session.example.",
      "'login.mybank.com' is only a subdomain the attacker chose. It does not make the site your bank.",
      "HTTPS is present, but this does not make the site trustworthy.",
    ],
  },
  {
    title: "Example 3: Delivery text message",
    sample: ["Your parcel is on hold. Pay a 1.99 fee: http://track-parcel.example/pay"],
    flags: [
      "Unexpected message asking for a small payment.",
      "Unknown link domain.",
      "Real delivery companies use their official app or website. Go there directly.",
    ],
  },
];
