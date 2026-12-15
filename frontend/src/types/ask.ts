export type AskResponse = {
  source_file: string
  text: string
  formatted: string
}

export type ApiErrorBody = {
  detail?: string
}