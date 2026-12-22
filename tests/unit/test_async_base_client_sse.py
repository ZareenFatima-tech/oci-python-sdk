# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates.  All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

import asyncio
from unittest.mock import Mock

import pytest
from aiohttp import StreamReader

import oci.async_base_client


def _reader(data):
    reader = StreamReader(Mock(), limit=256 * 1024)
    reader.feed_data(data)
    reader.feed_eof()
    return reader


async def _collect(content, **kwargs):
    return [line async for line in oci.async_base_client._iter_sse_lines(content, **kwargs)]


def test_large_sse_line_is_reassembled():
    line = b"data: " + b"x" * 524289 + b"\n"
    lines = asyncio.run(_collect(_reader(line)))
    assert lines == [line]


def test_many_small_sse_lines():
    expected = [b"data: %d\n" % index for index in range(100)]
    lines = asyncio.run(_collect(_reader(b"".join(expected))))
    assert lines == expected


def test_final_sse_line_without_newline():
    lines = asyncio.run(_collect(_reader(b"data: first\ndata: last")))
    assert lines == [b"data: first\n", b"data: last"]


def test_sse_line_over_maximum_size_raises_without_echoing_content():
    secret = b"secret-payload"
    data = b"data: " + secret + b"\n"
    with pytest.raises(ValueError, match="maximum supported size") as excinfo:
        asyncio.run(_collect(_reader(data), max_line_bytes=8))
    assert secret.decode() not in str(excinfo.value)
    assert "data:" not in str(excinfo.value)
