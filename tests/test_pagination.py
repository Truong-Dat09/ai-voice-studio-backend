from __future__ import annotations

from app.core.pagination import PaginationParams, create_page


def test_pagination_offset_and_limit() -> None:
    pagination = PaginationParams(page=3, page_size=25)
    assert pagination.offset == 50
    assert pagination.limit == 25


def test_create_page_metadata() -> None:
    pagination = PaginationParams(page=2, page_size=2)
    page = create_page(items=[3, 4], total=5, pagination=pagination)
    assert page.total_pages == 3
    assert page.has_next is True
    assert page.has_previous is True
