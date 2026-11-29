name: "Arclight"
designer: "RV"
license: "OFL"
category: "DISPLAY"
date_added: "2026-11-28"
fonts {
  name: "Arclight"
  style: "normal"
  weight: 300
  filename: "Arclight-Light.ttf"
  post_script_name: "Arclight-Light"
  full_name: "Arclight Light"
  copyright: "Copyright 2026 The Arclight Project Authors (https://github.com/q78717/font-arclight)"
}
fonts {
  name: "Arclight"
  style: "normal"
  weight: 400
  filename: "Arclight-Regular.ttf"
  post_script_name: "Arclight-Regular"
  full_name: "Arclight Regular"
  copyright: "Copyright 2026 The Arclight Project Authors (https://github.com/q78717/font-arclight)"
}
fonts {
  name: "Arclight"
  style: "normal"
  weight: 700
  filename: "Arclight-Bold.ttf"
  post_script_name: "Arclight-Bold"
  full_name: "Arclight Bold"
  copyright: "Copyright 2026 The Arclight Project Authors (https://github.com/q78717/font-arclight)"
}
subsets: "latin"
subsets: "latin-ext"
subsets: "menu"
source {
  repository_url: "https://github.com/q78717/font-arclight"
  files {
    source_file: "OFL.txt"
    dest_file: "OFL.txt"
  }
  files {
    source_file: "documentation/article/ARTICLE.en_us.html"
    dest_file: "article/ARTICLE.en_us.html"
  }
  files {
    source_file: "documentation/article/arclight-article.png"
    dest_file: "article/arclight-article.png"
  }
  files {
    source_file: "fonts/ttf/Arclight-Light.ttf"
    dest_file: "Arclight-Light.ttf"
  }
  files {
    source_file: "fonts/ttf/Arclight-Regular.ttf"
    dest_file: "Arclight-Regular.ttf"
  }
  files {
    source_file: "fonts/ttf/Arclight-Bold.ttf"
    dest_file: "Arclight-Bold.ttf"
  }
  branch: "main"
}
