import { readFile } from 'fs/promises';
import { execFile } from 'child_process';
import { atlantic, uploadEpubs } from '../src/book-utils';

jest.mock('fs/promises', () => ({
    readFile: jest.fn(),
}));
jest.mock('child_process', () => ({
    ...jest.requireActual('child_process'),
    execFile: jest.fn(),
}));

const readFileMock = readFile as jest.MockedFunction<typeof readFile>;
const execFileMock = execFile as unknown as jest.Mock;
const fetchMock = jest.fn();

describe('uploadEpubs', () => {
    const originalApiKey = process.env.HOMESERVER_API_KEY;
    const originalUploadUrl = process.env.NEWSPAPER_UPLOAD_URL;

    beforeEach(() => {
        jest.clearAllMocks();
        process.env.HOMESERVER_API_KEY = 'api-key';
        delete process.env.NEWSPAPER_UPLOAD_URL;
        global.fetch = fetchMock as typeof fetch;
        readFileMock.mockResolvedValue(Buffer.from('epub'));
        fetchMock.mockResolvedValue({
            status: 201,
            text: jest.fn(),
        });
    });

    afterAll(() => {
        if (originalApiKey === undefined) {
            delete process.env.HOMESERVER_API_KEY;
        } else {
            process.env.HOMESERVER_API_KEY = originalApiKey;
        }
        if (originalUploadUrl === undefined) {
            delete process.env.NEWSPAPER_UPLOAD_URL;
        } else {
            process.env.NEWSPAPER_UPLOAD_URL = originalUploadUrl;
        }
    });

    it('uploads generated EPUBs with API authentication', async () => {
        await uploadEpubs(['out/today-nytimes.epub']);

        expect(readFileMock).toHaveBeenCalledWith('out/today-nytimes.epub');
        expect(fetchMock).toHaveBeenCalledWith(
            new URL('https://files.timbhanson.com/api/ebooks/newspapers'),
            expect.objectContaining({
                method: 'POST',
                headers: { 'x-api-key': 'api-key' },
                body: expect.any(FormData),
            }),
        );
    });

    it('requires an API key before uploading', async () => {
        delete process.env.HOMESERVER_API_KEY;

        await expect(uploadEpubs(['out/today-nytimes.epub']))
            .rejects.toThrow('Missing HOMESERVER_API_KEY');
        expect(fetchMock).not.toHaveBeenCalled();
    });

    it('rejects files that are not EPUB newspapers', async () => {
        await expect(uploadEpubs(['out/today-nytimes.mobi']))
            .rejects.toThrow('Only EPUB newspapers may be uploaded');
        expect(fetchMock).not.toHaveBeenCalled();
    });

    it('rejects responses other than Created', async () => {
        fetchMock.mockResolvedValue({
            status: 403,
            text: jest.fn().mockResolvedValue('forbidden'),
        });

        await expect(uploadEpubs(['out/today-nytimes.epub']))
            .rejects.toThrow('Newspaper upload failed: 403 forbidden');
    });
});

describe('atlantic', () => {
    beforeEach(() => {
        jest.clearAllMocks();
        execFileMock.mockImplementation((...args: any[]) => args.at(-1)(null, 'converted', 'Camoufox diagnostic'));
    });

    it('accepts successful conversion with browser diagnostics on stderr', async () => {
        const outputFile = await atlantic();

        expect(outputFile).toMatch(/^out\/\d+-\d+-\d+-atlantic\.epub$/);
        expect(execFileMock).toHaveBeenCalledWith(
            'ebook-convert',
            ['atlantic.recipe', outputFile, '--epub-version', '3'],
            { maxBuffer: 2 * 1024 * 1024 },
            expect.any(Function),
        );
        expect(execFileMock).toHaveBeenNthCalledWith(2, 'calibre-debug',
            ['-e', 'scripts/normalize-atlantic-epub.py', '--', outputFile], expect.any(Function));
    });
    it('stops on conversion failure instead of returning a path for upload', async () => {
        execFileMock.mockImplementation((...args: any[]) => args.at(-1)(new Error('conversion failed')));
        await expect(atlantic()).rejects.toThrow('conversion failed');
    });

});
