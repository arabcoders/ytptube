import { DOCS_ENTRIES } from '~/composables/useDocs';

export type SectionId = 'downloads' | 'automation' | 'configuration' | 'tools' | 'docs';

type NavSection = {
  id: SectionId;
  label: string;
  icon: string;
};

type NavDefinition = {
  id: string;
  section: SectionId;
  group: string;
  label: string;
  pageLabel?: string;
  breadcrumbSectionLabel?: string;
  description: string;
  icon: string;
  to: string;
  matchPath?: string;
  excludeMatchPaths?: string[];
  sidebarVisible?: boolean;
  searchable?: boolean;
  navbarTitle?: string;
  requires?: 'file_logging' | 'console_enabled' | 'authenticated';
};

export type NavItem = NavDefinition & {
  sectionLabel: string;
  pageLabel: string;
  matchPath: string;
  sidebarVisible: boolean;
  searchable: boolean;
};

export type PageShell = {
  icon: string;
  sectionLabel: string;
  pageLabel: string;
  description: string;
};

type LocationPath = {
  path: string;
  hash?: string;
};

type NavAvailability = {
  fileLogging?: boolean;
  consoleEnabled?: boolean;
  authenticated?: boolean;
};

const SECTIONS: Array<NavSection> = [
  { id: 'downloads', label: 'common.downloads', icon: 'i-lucide-download' },
  { id: 'automation', label: 'app.nav.sections.automation', icon: 'i-lucide-workflow' },
  { id: 'configuration', label: 'app.nav.sections.configuration', icon: 'i-lucide-settings-2' },
  { id: 'tools', label: 'app.nav.sections.tools', icon: 'i-lucide-wrench' },
  { id: 'docs', label: 'app.nav.sections.docs', icon: 'i-lucide-book-open' },
];
const DOCS_INDEX_EXCLUSIONS = DOCS_ENTRIES.filter((entry) => entry.id !== 'docs-index').map(
  (entry) => entry.route,
);

const NavItems: Array<NavDefinition> = [
  {
    id: 'downloads',
    section: 'downloads',
    group: 'workspace',
    label: 'common.queue',
    pageLabel: 'common.queue',
    breadcrumbSectionLabel: 'app.nav.breadcrumbs.workspace',
    description: 'queue.description',
    icon: 'i-lucide-download',
    to: '/',
    matchPath: '/',
  },
  {
    id: 'history',
    section: 'downloads',
    group: 'workspace',
    label: 'common.history',
    pageLabel: 'common.history',
    breadcrumbSectionLabel: 'app.nav.breadcrumbs.workspace',
    description: 'history.description',
    icon: 'i-lucide-history',
    to: '/history',
    matchPath: '/history',
    navbarTitle: 'common.downloads',
  },
  {
    id: 'files',
    section: 'downloads',
    group: 'workspace',
    label: 'app.nav.labels.files',
    pageLabel: 'app.nav.labels.files',
    breadcrumbSectionLabel: 'app.nav.breadcrumbs.workspace',
    description: 'files.description',
    icon: 'i-lucide-folder-tree',
    to: '/browser',
    matchPath: '/browser',
  },
  {
    id: 'tasks',
    section: 'automation',
    group: 'automation',
    label: 'app.nav.labels.tasks',
    pageLabel: 'app.nav.labels.tasks',
    description: 'tasks.description',
    icon: 'i-lucide-list-todo',
    to: '/tasks',
    matchPath: '/tasks',
  },
  {
    id: 'task-definitions',
    section: 'automation',
    group: 'automation',
    label: 'app.nav.labels.taskDefinitions',
    pageLabel: 'app.nav.labels.taskDefinitions',
    description: 'taskDefinitions.description',
    icon: 'i-lucide-workflow',
    to: '/task_definitions',
    matchPath: '/task_definitions',
  },
  {
    id: 'presets',
    section: 'configuration',
    group: 'configuration',
    label: 'common.presets',
    pageLabel: 'common.presets',
    description: 'presets.description',
    icon: 'i-lucide-sliders-horizontal',
    to: '/presets',
    matchPath: '/presets',
  },
  {
    id: 'toolbox',
    section: 'configuration',
    group: 'configuration',
    label: 'toolbox.title',
    description: 'docs.entries.toolbox.description',
    icon: 'i-lucide-wrench',
    to: '/toolbox',
    requires: 'authenticated',
  },
  {
    id: 'custom-fields',
    section: 'configuration',
    group: 'configuration',
    label: 'common.customFieldsAction',
    pageLabel: 'common.customFieldsAction',
    description: 'customFields.description',
    icon: 'i-lucide-braces',
    to: '/dl_fields',
    matchPath: '/dl_fields',
  },
  {
    id: 'conditions',
    section: 'configuration',
    group: 'configuration',
    label: 'app.nav.labels.conditions',
    pageLabel: 'app.nav.labels.conditions',
    description: 'conditions.description',
    icon: 'i-lucide-filter',
    to: '/conditions',
    matchPath: '/conditions',
  },
  {
    id: 'retries',
    section: 'configuration',
    group: 'configuration',
    label: 'retries.title',
    description: 'retries.description',
    icon: 'i-lucide-repeat',
    to: '/retries',
  },
  {
    id: 'notifications',
    section: 'configuration',
    group: 'configuration',
    label: 'common.notifications',
    pageLabel: 'common.notifications',
    description: 'notificationsPage.description',
    icon: 'i-lucide-bell',
    to: '/notifications',
    matchPath: '/notifications',
  },
  {
    id: 'logs',
    section: 'tools',
    group: 'tools',
    label: 'app.nav.labels.logs',
    pageLabel: 'app.nav.labels.logs',
    description: 'logs.description',
    icon: 'i-lucide-file-text',
    to: '/logs',
    matchPath: '/logs',
    requires: 'file_logging',
  },
  {
    id: 'jobs',
    section: 'tools',
    group: 'tools',
    label: 'toolbox.jobs',
    description: 'toolbox.description',
    icon: 'i-lucide-list',
    to: '/jobs',
  },
  {
    id: 'console',
    section: 'tools',
    group: 'tools',
    label: 'app.nav.labels.console',
    pageLabel: 'app.nav.labels.console',
    description: 'console.description',
    icon: 'i-lucide-terminal',
    to: '/console',
    matchPath: '/console',
    requires: 'console_enabled',
  },
  {
    id: 'status',
    section: 'tools',
    group: 'tools',
    label: 'common.status',
    pageLabel: 'common.status',
    description: 'status.description',
    icon: 'i-lucide-activity',
    to: '/status',
    matchPath: '/status',
  },
  {
    id: 'diagnostics',
    section: 'tools',
    group: 'tools',
    label: 'app.nav.labels.diagnostics',
    pageLabel: 'app.nav.labels.diagnostics',
    description: 'diagnostics.description',
    icon: 'i-lucide-stethoscope',
    to: '/diagnostics',
    matchPath: '/diagnostics',
  },
  {
    id: 'limits',
    section: 'tools',
    group: 'tools',
    label: 'app.limits',
    pageLabel: 'app.downloadLimits',
    description: 'common.limitsDataDesc',
    icon: 'i-lucide-gauge',
    to: '/limits',
    matchPath: '/limits',
  },
  ...DOCS_ENTRIES.map<NavDefinition>((entry) => ({
    id: entry.id,
    section: 'docs',
    group: 'docs',
    label: entry.navLabel,
    pageLabel: entry.title,
    description: entry.description,
    icon: entry.icon,
    to: entry.route,
    matchPath: entry.route,
    excludeMatchPaths: entry.id === 'docs-index' ? DOCS_INDEX_EXCLUSIONS : undefined,
    sidebarVisible: entry.sidebarVisible,
  })),
  {
    id: 'changelog',
    section: 'docs',
    group: 'docs',
    label: 'app.nav.labels.changelog',
    pageLabel: 'app.nav.labels.changelog',
    description: 'changelog.description',
    icon: 'i-lucide-git-commit-horizontal',
    to: '/changelog',
    matchPath: '/changelog',
  },
];

const normalizePath = (value?: string | null): string => {
  if (!value || value === '/') {
    return '/';
  }

  const trimmed = value.replace(/\/+$/, '');
  return trimmed === '' ? '/' : trimmed;
};

const getSectionLabel = (sectionId: SectionId): string => {
  const section = SECTIONS.find((item) => item.id === sectionId);
  return section?.label ?? sectionId;
};

const resolveEntry = (entry: NavDefinition): NavItem => ({
  ...entry,
  sectionLabel: getSectionLabel(entry.section),
  pageLabel: entry.pageLabel ?? entry.label,
  matchPath: normalizePath(entry.matchPath ?? (entry.to.split(/[?#]/)[0] || '/')),
  sidebarVisible: entry.sidebarVisible !== false,
  searchable: entry.searchable !== false,
});

const resolvedNavigation = NavItems.map((entry) => resolveEntry(entry));

const matchesAvailability = (entry: NavItem, options: NavAvailability): boolean => {
  switch (entry.requires) {
    case 'file_logging':
      return options.fileLogging === true;

    case 'console_enabled':
      return options.consoleEnabled === true;

    case 'authenticated':
      return options.authenticated === true;

    default:
      return true;
  }
};

export const getNavItems = (options?: NavAvailability): Array<NavItem> => {
  if (!options) {
    return resolvedNavigation;
  }

  return resolvedNavigation.filter((entry) => matchesAvailability(entry, options));
};

export const getSearchNavItems = (options?: NavAvailability): Array<NavItem> =>
  getNavItems(options).filter((entry) => entry.searchable);

export const getNavSections = (): Array<NavSection> => {
  return SECTIONS;
};

export const getSidebarSections = (options?: NavAvailability) => {
  const entries = getNavItems(options).filter((entry) => entry.sidebarVisible);

  return SECTIONS.map((section) => ({
    ...section,
    items: entries.filter((entry) => entry.section === section.id),
  })).filter((section) => section.items.length > 0);
};

export const getNavItemById = (id: string): NavItem | undefined => {
  return resolvedNavigation.find((entry) => entry.id === id);
};

const isPathActive = (path: string, route: LocationPath): boolean => {
  const current = normalizePath(route.path);
  const target = normalizePath(path);

  if (target === '/') {
    return current === '/';
  }

  return current === target || current.startsWith(`${target}/`);
};

export const isNavItemActive = (entry: NavItem, route: LocationPath): boolean => {
  if (entry.excludeMatchPaths?.some((path) => isPathActive(path, route))) {
    return false;
  }

  return isPathActive(entry.matchPath, route);
};

export const getActiveNavItem = (
  route: LocationPath,
  options?: NavAvailability,
): NavItem | undefined => {
  return getNavItems(options)
    .filter((entry) => isNavItemActive(entry, route))
    .sort((left, right) => right.matchPath.length - left.matchPath.length)[0];
};

export const getPageShell = (id: string): PageShell | undefined => {
  const entry = getNavItemById(id);
  if (!entry) {
    return undefined;
  }

  return {
    icon: entry.icon,
    sectionLabel: entry.breadcrumbSectionLabel ?? entry.sectionLabel,
    pageLabel: entry.pageLabel,
    description: entry.description,
  };
};

export const requirePageShell = (id: string): PageShell => {
  const shell = getPageShell(id);

  if (!shell) {
    throw new Error(`Missing top-level navigation shell for '${id}'`);
  }

  return shell;
};
