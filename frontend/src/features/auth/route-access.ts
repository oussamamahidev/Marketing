// Public workflow guidance only. IdentityGate must not mount protected children without authority.
export interface RouteAccess {
  title: string;
  description: string;
  requirementsTitle: string;
  requirements: readonly string[];
  relatedPath: string;
  relatedLabel: string;
}
export const routeAccess = {
  connections: {
    title: 'Connections',
    description: 'Review Meta connections, account access and advertising currency.',
    requirementsTitle: 'Before connecting an advertising account',
    requirements: [
      'Sign in to see the accounts authorized for your seller.',
      'Your platform completes Meta authorization and account linking. A connection request alone does not finish setup.',
    ],
    relatedPath: '/settings#support',
    relatedLabel: 'Review platform connection setup',
  },
  campaigns: {
    title: 'Campaigns',
    description: 'Find campaigns by status, product, account and creation date.',
    requirementsTitle: 'Your campaign workspace',
    requirements: [
      'Sign in to load your seller’s saved campaigns and their observed status.',
      'Open a campaign to review publication warnings, reporting and available actions.',
    ],
    relatedPath: '/connections',
    relatedLabel: 'Review account requirements',
  },
  preparation: {
    title: 'Campaign studio',
    description: 'Prepare an account, product, creative and campaign direction for review.',
    requirementsTitle: 'What you need to prepare a proposal',
    requirements: [
      'Campaign management permission and an authorized MAD advertising account.',
      'Product and creative selections supplied by your platform; generated proposals need explicit human review.',
    ],
    relatedPath: '/connections',
    relatedLabel: 'Review advertising account requirements',
  },
  campaign: {
    title: 'Campaign detail',
    description: 'Inspect one campaign’s saved state, provider status and reporting.',
    requirementsTitle: 'Before opening this campaign',
    requirements: [
      'Sign in with the seller that owns this campaign. Access is checked before any campaign data loads.',
      'Publication, activation and reconciliation are separate states. Uncertain outcomes require authoritative status checks.',
    ],
    relatedPath: '/campaigns',
    relatedLabel: 'Return to campaigns',
  },
  proposals: {
    title: 'Proposals',
    description: 'Browse saved campaign drafts and open the available review information.',
    requirementsTitle: 'Saved drafts and human review',
    requirements: [
      'Sign in to load proposals belonging to your seller.',
      'A saved draft summary is not a complete approval snapshot. Review controls stay blocked when required evidence is unavailable.',
    ],
    relatedPath: '/campaigns/new',
    relatedLabel: 'Review campaign preparation requirements',
  },
  proposal: {
    title: 'Proposal review',
    description: 'Inspect a draft’s account, product, budget and available generated content.',
    requirementsTitle: 'Evidence required for review',
    requirements: [
      'Sign in with access to the seller that owns this draft.',
      'Full generated content and its matching approval evidence are required before a decision. Reloading a summary cannot recreate that evidence.',
    ],
    relatedPath: '/proposals',
    relatedLabel: 'Return to saved proposals',
  },
  approval: {
    title: 'Approval review',
    description: 'Review the exact proposal evidence before an explicit human decision.',
    requirementsTitle: 'Before approving a proposal',
    requirements: [
      'Approval permission, complete review evidence and matching server version, hash and expiry are required.',
      'Independent review remains unavailable until the server can provide a complete approval snapshot.',
    ],
    relatedPath: '/proposals',
    relatedLabel: 'Return to saved proposals',
  },
  publication: {
    title: 'Publication review',
    description:
      'Check approved material and observe a publication outcome without assuming activation.',
    requirementsTitle: 'Before publishing a campaign',
    requirements: [
      'A current approved proposal and the required publication safeguards must be available.',
      'A lost response can leave the outcome unknown. Do not start another publication to resolve uncertainty.',
    ],
    relatedPath: '/campaigns',
    relatedLabel: 'Review campaign status requirements',
  },
  analytics: {
    title: 'Analytics',
    description: 'Compare campaign reporting for a selected UTC date range.',
    requirementsTitle: 'How reporting becomes available',
    requirements: [
      'Sign in to load your seller’s campaign reports and choose a reporting period.',
      'Delivered-order outcomes and Meta-reported conversions are distinct. Missing observations remain unavailable.',
    ],
    relatedPath: '/campaigns',
    relatedLabel: 'Review campaign requirements',
  },
  report: {
    title: 'Campaign report',
    description:
      'Inspect daily performance, delivered-order profitability and evidence for one campaign.',
    requirementsTitle: 'Before reading this report',
    requirements: [
      'Access to this campaign and synchronized performance and commerce observations are required.',
      'Reports label estimated and unavailable values and show the UTC period used for each result.',
    ],
    relatedPath: '/analytics',
    relatedLabel: 'Return to analytics',
  },
  assistant: {
    title: 'Assistant',
    description: 'Explain campaigns, inspect metrics, read recommendations or prepare a proposal.',
    requirementsTitle: 'A focused assistant with your campaign context',
    requirements: [
      'Sign in to create or reopen your seller’s saved assistant thread.',
      'Choose an authorized campaign and a supported intent. Assistant messages cannot approve, publish or activate advertising.',
    ],
    relatedPath: '/campaigns',
    relatedLabel: 'Review campaign context requirements',
  },
  notifications: {
    title: 'Notifications',
    description: 'Read saved campaign, connection and operational notices for your seller.',
    requirementsTitle: 'Your notification feed',
    requirements: [
      'Sign in to load saved notices and filter unread items.',
      'Marking a notice read is an explicit action; opening this page does not acknowledge anything.',
    ],
    relatedPath: '/settings',
    relatedLabel: 'Review your workspace session',
  },
  admin: {
    title: 'Admin controls',
    description: 'Inspect the platform control for external Meta writes.',
    requirementsTitle: 'Restricted platform administration',
    requirements: [
      'Both platform administrator status and advertising administration permission are required.',
      'Control changes require explicit confirmation and a current server version; this page never changes a control on load.',
    ],
    relatedPath: '/settings',
    relatedLabel: 'Review your platform identity',
  },
} satisfies Record<string, RouteAccess>;
