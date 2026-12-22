// Every fact on the site lives here. Edit this file to add or change anything;
// no other file needs to change. Never add something Devshri hasn't confirmed.

export type Exhibit = {
  id: string;
  title: string;
  issuer?: string;
  year?: string;
  image?: string; // path under /public; leave out for no picture
  medal?: "gold" | "silver" | "bronze";
  description: string;
  guide: string; // what Zari says about it; run art/voice.mjs after changing one
  featured?: boolean;
  link?: { label: string; href: string };
};

export type Wing = { id: string; title: string; intro: string; items: Exhibit[]; compact?: boolean };

export const profile = {
  name: "Devshri Dhar",
  roles: ["B.Tech CS & AI student", "Web developer", "Web & UI/UX designer", "Freelancer"],
  base: "Delhi, India",
  email: "devshri23d@gmail.com",
  contactFormUrl: "", // paste the Google Form link here when it's ready
  links: [
    { label: "LinkedIn", href: "https://www.linkedin.com/in/devshri-dhar-70aab7293/" },
    { label: "GitHub", href: "https://github.com/Devshridhar" },
    { label: "Codeforces", href: "https://codeforces.com/profile/TojiFushiguro_DSD" },
    { label: "LeetCode", href: "https://leetcode.com/u/TojiFushiguro_DSD/" },
  ],
  goals: "Looking for a full-time role first, then internships, then freelance work.",
};

export const work = [
  {
    id: "worldquant",
    org: "WorldQuant",
    role: "Research Consultant, Expert level",
    when: "Since October 2026",
    description:
      "Research consultant at Expert level. Before that, I reached Bronze, Silver and then Gold level in the WorldQuant Challenge.",
    guide: "WorldQuant took Devshri from Challenge competitor to Research Consultant, Expert level.",
  },
  {
    id: "east-vest",
    org: "East Vest",
    role: "CMO",
    when: "Now",
    description:
      "A start-up making Chanderi vests. Roles aren't fixed yet, so I cover marketing as CMO and pitch in wherever the start-up needs it.",
    guide: "At East Vest, a young start-up, Devshri runs marketing as CMO and helps wherever needed.",
  },
  {
    id: "startup-pitchfest",
    org: "India Accelerator × E-Cell, Rishihood University",
    role: "Organising team, Startup Pitchfest",
    when: "2026",
    description:
      "Part of the team that organised the Startup Pitchfest with India Accelerator, where founders from across the country pitched their ideas to investors and industry experts.",
    guide: "Devshri helped organise a Startup Pitchfest with India Accelerator, where founders pitched to investors.",
    link: { label: "See the university's post", href: "https://www.instagram.com/p/Dgxab8JIQSH/" },
  },
  {
    id: "founders-on-the-loose",
    org: "E-Cell, Rishihood University",
    role: "Organising team, Founders on the Loose",
    when: "2026",
    description:
      "Part of the team that organised Founders on the Loose, an E-Cell event that brought together aspiring entrepreneurs at Rishihood University.",
    guide: "Devshri helped organise Founders on the Loose for the campus E-Cell.",
    link: { label: "Watch the event reel", href: "https://www.instagram.com/p/DhBCcDuyM0f/" },
  },
  {
    id: "freelance",
    org: "Freelance",
    role: "Design, web and more",
    when: "Ongoing",
    description: "Freelance work across several fields: selling designs, building websites and selling clothing.",
    guide: "Freelance: designs, websites, even clothing.",
  },
];

export const education = [
  { id: "rishihood", school: "Rishihood University", detail: "B.Tech, Computer Science & AI", when: "Current", guide: "Rishihood University: B.Tech in CS and AI, in progress." },
  { id: "st-josephs", school: "St. Joseph's School, Greater Noida", detail: "ISC, PCMB (Physics, Chemistry, Maths, Biology)", when: "School", guide: "St. Joseph's School: ISC with Physics, Chemistry, Maths and Biology." },
  { id: "nios", school: "NIOS", detail: "National Institute of Open Schooling", when: "Also studied", guide: "Devshri also studied through NIOS." },
];

export const skills = [
  { id: "python", name: "Python", note: "The language I use for research and problem solving.", guide: "Python is the core language." },
  { id: "web-dev", name: "Web development", note: "I build websites, this one included.", guide: "This whole museum is a web development sample." },
  { id: "web-design", name: "Web design", note: "I design sites that clients have paid for.", guide: "Web design: sold to freelance clients." },
  { id: "ui-ux", name: "UI/UX", note: "Interfaces and flows, from layout to interaction.", guide: "UI and UX: how it looks and how it works." },
];

const wq = (medal: "gold" | "silver" | "bronze", word: string): Exhibit => ({
  id: `worldquant-${medal}`,
  title: `WorldQuant Challenge, ${word} level`,
  issuer: "WorldQuant",
  image: `/exhibits/worldquant-${medal}.webp`,
  medal,
  description: `Certificate of Accomplishment for reaching ${word} level in the WorldQuant Challenge.`,
  guide: medal === "gold"
    ? "Gold: the last level Devshri reached in the WorldQuant Challenge before becoming a Research Consultant there."
    : `${word} level in the WorldQuant Challenge, one step on the way to Gold.`,
  featured: medal === "gold",
});

export const records: Wing[] = [
  {
    id: "projects",
    title: "Projects",
    intro: "Things built with a team, from idea to pitch.",
    items: [
      {
        id: "vastram",
        title: "Vastram, Hackit for the Jacket",
        issuer: "Rishihood University",
        year: "2026",
        image: "/exhibits/vastram-presenting-2026.webp",
        description:
          "At Rishihood's Hackit for the Jacket, team Vastram built a jacket brand from scratch focused on showcasing Indian artisans, working across product design, sourcing, pricing and market positioning. Devshri presented it on stage.",
        guide: "Vastram: Devshri's team built a jacket brand that showcases Indian artisans, from design to pitch.",
        featured: true,
        link: { label: "See the university's post", href: "https://www.instagram.com/p/Dg7tU4Qnwyo/" },
      },
    ],
  },
  {
    id: "achievements",
    title: "Achievements",
    intro: "Medals and levels reached.",
    items: [
      wq("gold", "Gold"),
      wq("silver", "Silver"),
      wq("bronze", "Bronze"),
      {
        id: "tug-of-war",
        title: "Sportsman, gold medal in tug of war",
        issuer: "St. Joseph's School, Greater Noida",
        image: "/exhibits/tug-of-war-medal.webp",
        medal: "gold",
        description: "I won a gold medal in tug of war.",
        guide: "Gold in tug of war at St. Joseph's. Proof Devshri knows how to pull with a team.",
      },
      {
        id: "presenter",
        title: "Presenter, gold medal",
        issuer: "At school",
        image: "/exhibits/presenter-medal-model.webp",
        medal: "gold",
        description: "I won a gold medal at school as a presenter. The picture is a 3D model, not the medal itself.",
        guide: "Gold for presenting, at school. The microphone is for that one.",
      },
    ],
  },
  {
    id: "competitions",
    title: "Competitions",
    intro: "Hackathons, chess, posters and speeches.",
    items: [
      { id: "build-with-ai", title: "Build with AI: ABC Build-a-thon", issuer: "TECH YUVA with Google Developer Group Gurugram", year: "2026", image: "/exhibits/build-with-ai-2026.webp", description: "Took part in Build with AI: ABC (Anybody Can Code), an intensive 8-hour buildathon on problem solving and hands-on software development, at ThoughtWorks, Gurugram on 24 October 2026.", guide: "An 8-hour AI buildathon with Google Developer Group Gurugram, October 2026." },
      { id: "codesprint", title: "CodeSprint 2026, Top 500 of 15,000+", issuer: "Elite Coders", year: "2026", image: "/exhibits/codesprint-top500-2026.webp", description: "Certificate of Appreciation from Elite Coders for a Top 500 rank in CodeSprint 2026, selected from more than 15,000 participants. Team CRUSADERS was also selected for the Grand Finale at UPES Dehradun on 22 November 2026.", guide: "CodeSprint 2026: top 500 out of more than 15,000, and a Grand Finale spot at UPES.", featured: true },
      { id: "chess", title: "Amar Ujala Junior Chess, final", issuer: "Amar Ujala", year: "2023", image: "/exhibits/amar-ujala-chess-2023.webp", description: "Played in the final of the Amar Ujala Junior Chess competition, October 2023.", guide: "Reached the final of a junior chess competition in 2023." },
      { id: "npcl", title: "Poster competition, appreciation", issuer: "NPCL", year: "2022", image: "/exhibits/npcl-poster-2022.webp", description: "Certificate of Appreciation for the poster competition during Quality Month, November 2022.", guide: "A poster competition, November 2022." },
      { id: "values", title: "Values of Life Contest, excellence", issuer: "Bhaktivedanta Academy for Culture and Education", year: "2016", image: "/exhibits/values-of-life-2016.webp", description: "Certificate of Excellence for the Values of Life Contest 2016, as a qualified candidate.", guide: "Qualified in the Values of Life Contest, 2016." },
      { id: "speech", title: "Hindi / English speech competition", issuer: "Stellar MI Citihomes", image: "/exhibits/speech-competition.webp", description: "Took part in the Hindi/English speech competition held for the birth anniversary of Gandhi and Shastri.", guide: "An early speech competition." },
    ],
  },
  {
    id: "olympiads",
    title: "Olympiads and quizzes",
    intro: "Science, maths and general knowledge, from school.",
    compact: true,
    items: [
      { id: "olympiad-science", title: "Orange Global Olympiad, Science", issuer: "Orange Education", year: "2019–20", image: "/exhibits/olympiad-science-2019.webp", description: "Took part in the Orange Global Olympiad 2019–20 in Science, school level, in Class 7.", guide: "The Science Olympiad, 2019–20." },
      { id: "olympiad-maths", title: "Orange Global Olympiad, Mathematics", issuer: "Orange Education", year: "2019–20", image: "/exhibits/olympiad-maths-2019.webp", description: "Took part in the Orange Global Olympiad 2019–20 in Mathematics, school level, in Class 7.", guide: "The Maths Olympiad, same year." },
      { id: "cbci", title: "CBCI Education MasterMinds quiz", issuer: "Catholic Bishops' Conference of India", year: "2018–19", image: "/exhibits/cbci-masterminds-2018.webp", description: "Took part in the CBCI Education MasterMinds quiz programme 2018–19, in Class 6.", guide: "A national quiz programme, 2018–19." },
      { id: "byjus", title: "BYJU'S Scholarship Test", issuer: "BYJU'S", year: "2018", image: "/exhibits/byjus-scholarship-2018.webp", description: "Took part in the BYJU'S Scholarship Test on 1 July 2018.", guide: "The BYJU'S Scholarship Test, 2018." },
    ],
  },
  {
    id: "school",
    title: "School honours",
    intro: "Where it started.",
    compact: true,
    items: [
      { id: "science-expo", title: "Science Expo, excellence", issuer: "Greatmen International School", year: "2013–14", image: "/exhibits/science-expo-2013.webp", description: "Certificate of Excellence for the Science Expo at the annual exhibition, 2013–14.", guide: "A Science Expo, 2013–14." },
      { id: "yellow-day", title: "Yellow Day competition, third place", issuer: "Sri Sri Ravishankar Balmandir", year: "2013", image: "/exhibits/yellow-day-2013.webp", description: "Certificate for Excellence for third place in the Yellow Day competition.", guide: "Third place, very early on." },
    ],
  },
];

export const rooms = [
  { href: "/about", title: "About", line: "Who I am and where I studied." },
  { href: "/work", title: "Work", line: "East Vest, WorldQuant and freelance." },
  { href: "/skills", title: "Skills", line: "What I build with." },
  { href: "/records", title: "Awards", line: "Every certificate and medal." },
  { href: "/contact", title: "Contact", line: "How to reach me." },
];
