package com.course.api.model;

import java.util.Objects;

public class Book {
    private Integer id;
    private String title;
    private String author;
    private Integer year;
    private String genre;
    private Boolean available;

    public Book() {
    }

    public Book(Integer id, String title, String author, Integer year, String genre, Boolean available) {
        this.id = id;
        this.title = title;
        this.author = author;
        this.year = year;
        this.genre = genre;
        this.available = available;
    }

    public Integer getId() {
        return id;
    }

    public void setId(Integer id) {
        this.id = id;
    }

    public String getTitle() {
        return title;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public String getAuthor() {
        return author;
    }

    public void setAuthor(String author) {
        this.author = author;
    }

    public Integer getYear() {
        return year;
    }

    public void setYear(Integer year) {
        this.year = year;
    }

    public String getGenre() {
        return genre;
    }

    public void setGenre(String genre) {
        this.genre = genre;
    }

    public Boolean getAvailable() {
        return available;
    }

    public void setAvailable(Boolean available) {
        this.available = available;
    }

    @Override
    public boolean equals(Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof Book book)) {
            return false;
        }
        return Objects.equals(id, book.id)
                && Objects.equals(title, book.title)
                && Objects.equals(author, book.author)
                && Objects.equals(year, book.year)
                && Objects.equals(genre, book.genre)
                && Objects.equals(available, book.available);
    }

    @Override
    public int hashCode() {
        return Objects.hash(id, title, author, year, genre, available);
    }
}
