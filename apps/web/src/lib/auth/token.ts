/**
 * The one place a bearer token is supplied to the API client.
 *
 * There is no sign-in yet: the API runs with a development auth bypass, so this
 * returns null and no Authorization header is sent. Replace the body when an
 * auth provider is added.
 */
export type GetToken = () => Promise<string | null>;

export const getToken: GetToken = async () => null;
