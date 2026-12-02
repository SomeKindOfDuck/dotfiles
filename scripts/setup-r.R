# R itself is supplied by Ubuntu. Keep the language-server version used here.
target <- "0.3.15"
if (requireNamespace("languageserver", quietly = TRUE) &&
    as.character(packageVersion("languageserver")) == target) quit(status = 0)
lib <- path.expand(Sys.getenv("R_LIBS_USER"))
dir.create(lib, recursive = TRUE, showWarnings = FALSE)
.libPaths(c(lib, .libPaths()))
options(repos = c(CRAN = "https://cloud.r-project.org"), timeout = 300)
# New fs releases otherwise require a separately installed system libuv.
Sys.setenv(USE_BUNDLED_LIBUV = "1")
dependencies <- c("callr", "collections", "fs", "jsonlite", "lintr", "R6",
                  "roxygen2", "stringi", "styler", "xml2", "xmlparsedata")
install.packages(dependencies, lib = lib, Ncpus = 2)
filename <- paste0("languageserver_", target, ".tar.gz")
archive <- tempfile(fileext = ".tar.gz")
url <- paste0(getOption("repos")[[1]], "/src/contrib/Archive/languageserver/", filename)
download.file(url, archive, quiet = TRUE)
install.packages(archive, repos = NULL, type = "source", lib = lib)
stopifnot(requireNamespace("languageserver", quietly = TRUE),
          as.character(packageVersion("languageserver")) == target)
