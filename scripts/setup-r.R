# Keep R/radian and research libraries intact; the editor has its own R library.
target <- "0.3.22"
lib <- path.expand("~/.local/share/dotfiles/r-library")
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(lib, .libPaths()))
installed <- tryCatch(as.character(packageVersion("languageserver", lib.loc = lib)),
                      error = function(e) "")
if (installed == target) quit(status = 0)
options(repos = c(CRAN = "https://cloud.r-project.org"), timeout = 300)
# New fs releases otherwise require a separately installed system libuv.
Sys.setenv(USE_BUNDLED_LIBUV = "1")
dependencies <- c("callr", "collections", "digest", "fs", "jsonlite", "lintr", "R6",
                  "roxygen2", "stringi", "styler", "xml2", "xmlparsedata")
missing <- dependencies[!vapply(dependencies, requireNamespace, logical(1), quietly = TRUE)]
if (length(missing)) install.packages(missing, lib = lib, Ncpus = 2)
filename <- paste0("languageserver_", target, ".tar.gz")
archive <- tempfile(fileext = ".tar.gz")
url <- paste0(getOption("repos")[[1]], "/src/contrib/", filename)
tryCatch(download.file(url, archive, quiet = TRUE), error = function(e) {
  download.file(paste0(getOption("repos")[[1]], "/src/contrib/Archive/languageserver/", filename), archive, quiet = TRUE)
})
install.packages(archive, repos = NULL, type = "source", lib = lib)
stopifnot(requireNamespace("languageserver", quietly = TRUE),
          as.character(packageVersion("languageserver", lib.loc = lib)) == target)
