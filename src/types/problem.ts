// A virtual repository: file paths mapped to source code.
export type RepositoryFiles = Record<string, string>;

export type Difficulty = "Easy" | "Medium" | "Hard";

// Public assessment data.
// Never include hidden tests or reference solutions here.
export interface Problem {
  id: string;
  title: string;
  difficulty: Difficulty;
  description: string;
  files: RepositoryFiles;
}