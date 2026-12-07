// Optional Windows SDK H.264 encoder for the review runner when FFmpeg is unavailable.
// Reads tightly packed, bottom-up BGRX frames. Build instructions are in DISK-01-06.md.
#include <windows.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <wrl/client.h>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <io.h>
#include <vector>
#include <fstream>

using Microsoft::WRL::ComPtr;
static void check(HRESULT hr) {
    if (FAILED(hr)) {
        std::fprintf(stderr, "Media Foundation HRESULT 0x%08lx\n", (unsigned long)hr);
        std::exit(2);
    }
}

static ComPtr<IMFMediaType> video_type(GUID subtype, UINT32 width, UINT32 height, UINT32 fps) {
    ComPtr<IMFMediaType> type;
    check(MFCreateMediaType(&type));
    check(type->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video));
    check(type->SetGUID(MF_MT_SUBTYPE, subtype));
    check(type->SetUINT32(MF_MT_INTERLACE_MODE, MFVideoInterlace_Progressive));
    check(MFSetAttributeSize(type.Get(), MF_MT_FRAME_SIZE, width, height));
    check(MFSetAttributeRatio(type.Get(), MF_MT_FRAME_RATE, fps, 1));
    check(MFSetAttributeRatio(type.Get(), MF_MT_PIXEL_ASPECT_RATIO, 1, 1));
    return type;
}

// Decode a packed top-down RGB thumbnail plus the complete sample timestamps.
// This also checks the actual H.264 stream, frame orientation and container clock.
static int inspect(const wchar_t* path, const wchar_t* ppm, const wchar_t* times) {
    check(CoInitializeEx(nullptr, COINIT_MULTITHREADED));
    check(MFStartup(MF_VERSION));
    ComPtr<IMFAttributes> attrs;
    check(MFCreateAttributes(&attrs, 1));
    check(attrs->SetUINT32(MF_SOURCE_READER_ENABLE_VIDEO_PROCESSING, TRUE));
    ComPtr<IMFSourceReader> reader;
    check(MFCreateSourceReaderFromURL(path, attrs.Get(), &reader));
    const DWORD stream = MF_SOURCE_READER_FIRST_VIDEO_STREAM;
    ComPtr<IMFMediaType> rgb;
    check(MFCreateMediaType(&rgb));
    check(rgb->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video));
    check(rgb->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_RGB32));
    check(reader->SetCurrentMediaType(stream, nullptr, rgb.Get()));
    ComPtr<IMFMediaType> actual;
    check(reader->GetCurrentMediaType(stream, &actual));
    UINT32 w, h;
    check(MFGetAttributeSize(actual.Get(), MF_MT_FRAME_SIZE, &w, &h));
    std::ofstream clock(times);
    DWORD count = 0;
    for (;;) {
        ComPtr<IMFSample> sample;
        DWORD flags;
        LONGLONG time;
        check(reader->ReadSample(stream, 0, nullptr, &flags, &time, &sample));
        if (sample) {
            clock << time << '\n';
            if (count++ == 0) {
                ComPtr<IMFMediaBuffer> buf;
                check(sample->ConvertToContiguousBuffer(&buf));
                ComPtr<IMF2DBuffer> two;
                BYTE* top;
                LONG stride;
                if (SUCCEEDED(buf.As(&two))) {
                    check(two->Lock2D(&top, &stride));
                } else {
                    check(buf->Lock(&top, nullptr, nullptr));
                    stride = static_cast<LONG>(MFGetAttributeUINT32(actual.Get(), MF_MT_DEFAULT_STRIDE, -4 * w));
                    if (stride < 0) top += (h - 1) * size_t(-stride);
                }
                std::ofstream image(ppm, std::ios::binary);
                image << "P6\n" << w << ' ' << h << "\n255\n";
                for (UINT32 y = 0; y < h; ++y) {
                    BYTE* row = top + (long long)y * stride;
                    for (UINT32 x = 0; x < w; ++x) {
                        const BYTE* bgr = row + 4*x;
                        image.put(bgr[2]).put(bgr[1]).put(bgr[0]);
                    }
                }
                if (two) check(two->Unlock2D());
                else check(buf->Unlock());
            }
        }
        if (flags & MF_SOURCE_READERF_ENDOFSTREAM) break;
    }
    return count ? 0 : 4;
}

int wmain(int argc, wchar_t** argv) {
    if (argc != 5) return 1;
    if (!wcscmp(argv[1], L"--inspect")) return inspect(argv[2], argv[3], argv[4]);
    UINT32 width = _wtoi(argv[2]), height = _wtoi(argv[3]), fps = _wtoi(argv[4]);
    if (!width || !height || !fps || width > 8192 || height > 8192 || fps > 240) return 1;
    _setmode(_fileno(stdin), _O_BINARY);
    check(CoInitializeEx(nullptr, COINIT_MULTITHREADED));
    check(MFStartup(MF_VERSION));
    ComPtr<IMFSinkWriter> writer;
    check(MFCreateSinkWriterFromURL(argv[1], nullptr, nullptr, &writer));
    auto output = video_type(MFVideoFormat_H264, width, height, fps);
    check(output->SetUINT32(MF_MT_AVG_BITRATE, 20000000));
    DWORD stream;
    check(writer->AddStream(output.Get(), &stream));
    auto input = video_type(MFVideoFormat_RGB32, width, height, fps);
    check(writer->SetInputMediaType(stream, input.Get(), nullptr));
    check(writer->BeginWriting());
    const DWORD bytes = width * height * 4;
    std::vector<BYTE> frame(bytes);
    LONGLONG i = 0;
    for (;;) {
        size_t n = std::fread(frame.data(), 1, bytes, stdin);
        if (!n && std::feof(stdin)) break;
        if (n != bytes) return 3;
        ComPtr<IMFMediaBuffer> buffer;
        check(MFCreateMemoryBuffer(bytes, &buffer));
        BYTE* dest;
        check(buffer->Lock(&dest, nullptr, nullptr));
        memcpy(dest, frame.data(), bytes);
        check(buffer->Unlock());
        check(buffer->SetCurrentLength(bytes));
        ComPtr<IMFSample> sample;
        check(MFCreateSample(&sample));
        check(sample->AddBuffer(buffer.Get()));
        const LONGLONG t = i * 10000000 / fps;
        check(sample->SetSampleTime(t));
        check(sample->SetSampleDuration((i + 1) * 10000000 / fps - t));
        check(writer->WriteSample(stream, sample.Get()));
        ++i;
    }
    check(writer->Finalize());
    writer.Reset();
    MFShutdown();
    CoUninitialize();
    return 0;
}
