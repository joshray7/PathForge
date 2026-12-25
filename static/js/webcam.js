/**
 * PathForge WebMCP tool registry.
 *
 * Exposes 8 structured tools an AI agent can discover and call, instead of
 * having to visually parse PathForge's UI. 6 are read-only, 2 change state
 * (adding a project, completing a lesson) and are treated more cautiously.
 *
 * Security model: every fetch() here relies on the browser's existing
 * session cookie for authentication — the same login the human already
 * has. No tool ever asks for or accepts a user ID; the server always
 * derives the user from the session (see routes/agent.py). Write calls
 * include the page's real CSRF token, the same protection every form on
 * the site already has.
 *
 * If this browser doesn't support WebMCP, registerPathForgeTools() logs a
 * warning and returns — the rest of PathForge works exactly as before.
 *
 * NOTE: the API lives on navigator.modelContext, not document.modelContext
 * — verified against current WebMCP documentation/tutorials, not assumed.
 */

function pathforgeCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.content : '';
}

async function pathforgeAgentFetch(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': pathforgeCsrfToken(),
      ...(options.headers || {}),
    },
  });
  return response.json();
}

function registerPathForgeTools() {
  if (!('modelContext' in navigator)) {
    console.warn('WebMCP unavailable in this browser — PathForge continues working normally without it.');
    return;
  }

  // ---------- Read tools ----------

  navigator.modelContext.registerTool({
    name: 'search_careers',
    title: 'Search Careers',
    description: "Search PathForge's career catalog by name (e.g. 'software', 'data').",
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Search text, e.g. "software" or "AI"' },
      },
    },
    annotations: { readOnlyHint: true },
    execute: async (input) => {
      const q = encodeURIComponent(input?.query || '');
      return pathforgeAgentFetch(`/api/agent/careers/search?q=${q}`);
    },
  });

  navigator.modelContext.registerTool({
    name: 'get_career_roadmap',
    title: 'Get Career Roadmap',
    description: 'Get the full structured roadmap (modules, lessons, projects) for a specific career.',
    inputSchema: {
      type: 'object',
      properties: {
        slug: { type: 'string', description: 'The career slug, e.g. "software-engineer"' },
      },
      required: ['slug'],
    },
    annotations: { readOnlyHint: true },
    execute: async (input) => {
      return pathforgeAgentFetch(`/api/agent/careers/${encodeURIComponent(input.slug)}/roadmap`);
    },
  });

  navigator.modelContext.registerTool({
    name: 'get_user_progress',
    title: 'Get User Progress',
    description: "Get the authenticated user's current career roadmap progress — career, current module/lesson, completed and remaining work.",
    inputSchema: { type: 'object', properties: {} },
    annotations: { readOnlyHint: true },
    execute: async () => pathforgeAgentFetch('/api/agent/progress'),
  });

  navigator.modelContext.registerTool({
    name: 'get_next_recommended_action',
    title: 'Get Next Recommended Action',
    description: "Get the single next thing the authenticated user should focus on, based on their real roadmap progress.",
    inputSchema: { type: 'object', properties: {} },
    annotations: { readOnlyHint: true },
    execute: async () => pathforgeAgentFetch('/api/agent/next-action'),
  });

  navigator.modelContext.registerTool({
    name: 'find_projects',
    title: 'Find Projects',
    description: "Find portfolio projects for the user's current career, optionally filtered by skill or difficulty.",
    inputSchema: {
      type: 'object',
      properties: {
        skill: { type: 'string', description: 'e.g. "APIs", "Figma"' },
        difficulty: { type: 'string', description: 'e.g. "Starter", "Core", "Advanced"' },
      },
    },
    annotations: { readOnlyHint: true },
    execute: async (input) => {
      const params = new URLSearchParams();
      if (input?.skill) params.set('skill', input.skill);
      if (input?.difficulty) params.set('difficulty', input.difficulty);
      return pathforgeAgentFetch(`/api/agent/projects/search?${params.toString()}`);
    },
  });

  navigator.modelContext.registerTool({
    name: 'get_learning_resources',
    title: 'Get Learning Resources',
    description: 'Get the curated resources (docs, articles, guides) attached to a specific lesson.',
    inputSchema: {
      type: 'object',
      properties: {
        lesson_id: { type: 'number', description: 'The numeric lesson ID' },
      },
      required: ['lesson_id'],
    },
    annotations: { readOnlyHint: true },
    execute: async (input) => {
      return pathforgeAgentFetch(`/api/agent/lessons/${input.lesson_id}/resources`);
    },
  });

  // ---------- Write tools — change real state, handled more cautiously ----------

  navigator.modelContext.registerTool({
    name: 'add_project_to_roadmap',
    title: 'Add Project to Roadmap',
    description: "Add a project to the authenticated user's active roadmap and mark it in progress. Only use after the user has confirmed which project they want.",
    inputSchema: {
      type: 'object',
      properties: {
        project_id: { type: 'number', description: 'The numeric project ID to add' },
      },
      required: ['project_id'],
    },
    annotations: { readOnlyHint: false, destructiveHint: false },
    execute: async (input) => {
      return pathforgeAgentFetch('/api/agent/roadmap/projects', {
        method: 'POST',
        body: JSON.stringify({ project_id: input.project_id }),
      });
    },
  });

  navigator.modelContext.registerTool({
    name: 'mark_lesson_complete',
    title: 'Mark Lesson Complete',
    description: "Mark a lesson complete for the authenticated user. Only use when the user explicitly says they've finished it.",
    inputSchema: {
      type: 'object',
      properties: {
        lesson_id: { type: 'number', description: 'The numeric lesson ID to complete' },
      },
      required: ['lesson_id'],
    },
    annotations: { readOnlyHint: false, destructiveHint: false },
    execute: async (input) => {
      return pathforgeAgentFetch(`/api/agent/lessons/${input.lesson_id}/complete`, {
        method: 'POST',
      });
    },
  });

  console.log('PathForge WebMCP tools registered: 8 tools available to agents.');
}

registerPathForgeTools();