export const quizSets = [
  {
    id: "phishing",
    title: "Phishing Awareness Quiz",
    description: "6 questions about spotting phishing.",
    questions: [
      {
        q: "An email says your account will be closed in 24 hours unless you click a link. What is the best action?",
        options: [
          "Click the link quickly so you do not lose access",
          "Reply to the email asking if it is real",
          "Do not click. Open the official website yourself or contact the company another way",
          "Forward it to all your friends as a warning",
        ],
        answer: 2,
        explain: "Urgency is a classic phishing trick. Go to the real site yourself instead of using the link.",
      },
      {
        q: "Which web address is the most suspicious?",
        options: [
          "https://www.mybank.com/login",
          "https://mybank.com.secure-verify.example/login",
          "https://www.mybank.com/help",
          "https://support.mybank.com",
        ],
        answer: 1,
        explain: "The real domain is the part just before the first single slash. Here it is secure-verify.example, not mybank.com.",
      },
      {
        q: "You get an attachment named invoice.pdf.exe. What is it most likely to be?",
        options: [
          "A normal PDF file",
          "A program disguised as a PDF",
          "A safe image",
          "A compressed folder",
        ],
        answer: 1,
        explain: ".exe means it is a program. Attackers add a fake .pdf before it to trick you. Do not open it.",
      },
      {
        q: "A website shows a padlock and https://. Does that prove it is safe?",
        options: [
          "Yes, the site is verified as honest",
          "Yes, phishing sites cannot use HTTPS",
          "No, it only means the connection is encrypted",
          "No, the padlock only appears on fake sites",
        ],
        answer: 2,
        explain: "Phishing sites can also use HTTPS. The padlock protects the connection, not the intentions of the site owner.",
      },
      {
        q: "Someone calls saying they are IT support and asks for the one-time code sent to your phone. What do you do?",
        options: [
          "Read the code to them",
          "Refuse and hang up. Never share one-time codes",
          "Share only the first three digits",
          "Ask them to email you instead",
        ],
        answer: 1,
        explain: "One-time codes prove it is you. Real support never needs them. Sharing one can give the attacker access.",
      },
      {
        q: "You receive a suspicious email at work. What should you do?",
        options: [
          "Delete it and say nothing",
          "Forward it to colleagues to ask their opinion",
          "Report it to your IT or security team",
          "Open it on another computer to test",
        ],
        answer: 2,
        explain: "Reporting helps the security team protect everyone. Do not forward it around or open it elsewhere.",
      },
    ],
  },
  {
    id: "general",
    title: "Cybersecurity Basics Quiz",
    description: "7 questions on core security ideas.",
    questions: [
      {
        q: "What does SHA-256 produce from a file?",
        options: [
          "A smaller copy of the file",
          "A fixed-length fingerprint (hash) of the file",
          "An encrypted version you can decrypt",
          "A password for the file",
        ],
        answer: 1,
        explain: "A hash is a 64-character fingerprint. Changing even one byte of the file gives a completely different hash.",
      },
      {
        q: "Which is the best protection against losing files to ransomware?",
        options: [
          "Paying the ransom",
          "Offline or offsite backups you have tested",
          "A longer Wi-Fi password",
          "Using private browsing",
        ],
        answer: 1,
        explain: "Good backups let you restore files without paying.",
      },
      {
        q: "What does multi-factor authentication (MFA) mean?",
        options: [
          "Using a very long password",
          "Logging in from many devices",
          "Proving your identity with two or more different kinds of proof",
          "Having several accounts",
        ],
        answer: 2,
        explain: "For example a password (something you know) plus a code from your phone (something you have).",
      },
      {
        q: "What is the main difference between hashing and encryption?",
        options: [
          "They are the same thing",
          "Hashing is one way; encryption can be reversed with a key",
          "Encryption is one way; hashing needs a key",
          "Hashing is only used for images",
        ],
        answer: 1,
        explain: "You cannot turn a hash back into the original data. You can decrypt encrypted data with the right key.",
      },
      {
        q: "What does a firewall mainly do?",
        options: [
          "Removes all viruses",
          "Allows or blocks network traffic based on rules",
          "Encrypts your files",
          "Makes your internet faster",
        ],
        answer: 1,
        explain: "A firewall filters traffic. It does not replace updates, safe habits or security software.",
      },
      {
        q: "What is required before an ethical hacker tests a system?",
        options: [
          "A fast computer",
          "Written permission from the owner",
          "A public announcement",
          "Nothing, if the intention is good",
        ],
        answer: 1,
        explain: "Testing without permission is illegal, even with good intentions.",
      },
      {
        q: "Which password is generally stronger?",
        options: [
          "P@ssw0rd1",
          "Summer2024!",
          "four random unrelated words joined together",
          "qwerty123",
        ],
        answer: 2,
        explain: "Long random passphrases are hard to guess. The others follow common patterns attackers try first.",
      },
    ],
  },
];
