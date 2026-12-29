# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""The parts of a make-up, and face tattoos (Save Garage 1.71.0; players on Discord asked for lipstick, eyeliner and
eyeshadow of their own beside the whole make-ups of makeups.py). The 3D Wardrobe's Make-up panel shows each on Lucia's
face (ui/wardrobe/makeup.js, makeup-list.js) and puts the picked ones in her look as Custom hash's part 'overlay'
(charlookshash.py; Experimental, not seen in the game yet).

Each kind is a wardrobe category of its own, and the game draws one kit of a category: a lipstick takes the place of
another lipstick, not of the eyeliner (charlookshash._put). A piece comes in several strengths, each a kit of its own
that names the full one as its template and changes only the strength (0 to 255). A face tattoo goes in beside the others.
Not here: pieces that change nothing on her face. Made by a private tool from the game's own records."""
CATEGORY = {'look': 'd45cc3ce', 'lips': '9f7ce58f', 'liner': '424f80a0', 'shadow': '8cbffd53', 'blush': '83973cba'}
KINDS = {
    'look': frozenset((
        '002905f6 00403ff5 0061bc68 099f2f42 0a9c912d 0ad80442 0c0bfeba 0d20e469 0d28970f 0e4eefc4 100cff2e 10684515 '
        '108caf7a 1148478f 1210adbb 13363480 145642a7 1669218f 1728c023 1883004d 192e3607 1b7ebd54 1bff70ed 1f1a8745 '
        '1f8e4421 217cf195 236aea60 24c44db6 25a03e7a 2616b4f1 28489216 2b7a5f67 2d8b0d9a 2e6af0aa 2f6143e2 2f6197ca '
        '2fced12b 3492ab4f 349aea07 35b23a8f 372323d8 3767b6a4 3809c37e 390e6d32 39457924 3b7dcadf 3c38ea07 3d640de2 '
        '3fb039bd 406d0aca 40b187f4 4608b0a3 47910f15 4871740b 4c63d57b 4d174a33 4d296f3d 4d485ec6 4d49003a 4e496e73 '
        '4fa0e920 4fc49bfe 4ff6ffec 50628a84 5296fb32 53eceb26 5409a8d1 54212354 54f8a6b5 54fc0d3d 56bbe31c 57fbb6d3 '
        '592bf270 593b8364 5a099d1e 5bfe7c90 5cb5c7e4 5d32620a 603cdbf5 60a6fbe1 62094304 62dfe663 657c3cd4 6640c93e '
        '676bbcc8 67a51f49 680af1f0 681e843e 697a895d 699d48e4 6c32056b 6c7a7ef0 6c861bf4 6e6a2cba 721bd5a6 727d024f '
        '75021a29 75c86297 760eeddd 76d3cf7e 789290fc 79765cc5 79cca62b 8019f0dc 80835efe 80ac513d 814d0d64 81cf61e9 '
        '8251c23c 83fb6d9e 84514cd7 855391bd 8583f477 860e5f28 873e4484 8786c44a 884da10e 89a29f3c 8a85a5c7 8bd130b7 '
        '8d44ac77 8d5e6704 905fef07 9066ade0 90bf2326 9380e5d4 940cb097 94925315 94f19f3c 95b8decd 96886b53 970f4b51 '
        '97313d2e 987b8cfc 991e9b5f 9cdb49b6 9ce53d88 9eec288b 9f36917c 9fc12264 a0185497 a2a8c90f a44d26f6 a66d867f '
        'a726b064 a7847c8a a7fe234c a88c7c83 a94a4604 ac096ceb ad48325c aea73211 af482013 b1533f41 b184c8a1 b2944fbb '
        'b3a14e6b b3a1c5dc b50909ed b5f28139 b6673b41 b7bd0171 b898604f baeac1bd bb90ec56 bd209a59 bd620cce be17d0b4 '
        'be290d6f be79a229 bf618e38 c39e7a42 c3a49de4 c4e73867 c97c519b ca4aa8e3 cc3a2b8a cdfb770c cee82e08 cfadfb87 '
        'cfea58a7 d19243e3 d22061a0 d323c521 d4b0f805 d6784d20 d76162f2 da8f0a9b dac55c8b db730bb4 dbcc9783 dccef7e4 '
        'dd9cf41b ddd9cbfb dedbc605 df30f7c0 e7e7018b e8e28cbc e97db5fb eb110f23 eb489d84 ecf41b6a ef8eafd5 f0d36835 '
        'f2fc70ad f4470bf0 f5f907c8 f67c7455 f75763c5 f941f989 f9bb3a4a fa065081 fa120f99 fdcade31 ff82db73'
    ).split()),
    'blush': frozenset((
        '05c11a48 0ef64acd 147c5949 18240032 1bf13826 2377e67a 244783b5 2bc924f8 2d64ad21 2d88150f 2d9b2b20 2ddbbe18 '
        '31b182ed 33bd0d4c 3c8fc909 444fd895 47d6e07b 4ede6da6 560c7c0e 56204bca 5a8855a6 5ef160a4 5fd460b7 60f1d5ed '
        '6a01a3f8 715eb986 740b142d 7ac889c8 7b8d470f 7cc80a94 7e601e1c 8167b7f8 82218427 881c5c06 8ed47070 8f1ba9be '
        'a2af7166 a3ca1a98 ae1aac2d b27037e4 b50acac9 b854c3ad b90437a9 be2cc5f4 c370da70 c8fc62d3 cb75039e cbbd4a3e '
        'd369bb07 d48ffc23 e3d02903 e5899b0a e725cb70 e9956431 eb47320e ee5d3044 f1562781 f4a06eb7 f5c27f08 f7ed5f35 '
        'fc427f1b ffc3d28a'
    ).split()),
    'lips': frozenset((
        '015d3a11 0228ba3d 026eabcb 027d4eaf 038aa37c 04265b17 04bbb030 061ad6fe 064f1be6 06f11de2 09423a3b 09577d41 '
        '0b2cb6f1 0b3b680d 0b5d2099 0c0b5853 0cb7279c 0d8a7527 0ddd8537 0dee97f6 0e2212c3 0e453222 0eb6a686 0f382ce2 '
        '0fd502a9 1019ce70 11d9e13f 12053ef3 1231c0e2 13a0fe9b 15985bf5 16194586 16515351 16c8cd50 1723aa1c 17438c7f '
        '179423cb 18ead98c 19361ef6 19e8fbc6 1afd7ee8 1c10f978 1c3e7fd4 1c5410ee 1d1c611b 1dc804f4 1e0585c3 1f3250fd '
        '1f36894a 1fcee9fb 1fee7b0c 2092fd98 20d56978 21d7afa4 225b386d 23659bd7 2394faea 23c3a65d 248de582 2504cb69 '
        '2571b121 26e3e474 27adb49b 27f383d0 28b33e36 28c56960 28ec6993 2951a6c0 29e60886 2c8f7fcd 2d7e328d 2e6b9fd5 '
        '2e9a205d 2fd788eb 300608fa 30158a0e 304dbed3 31a50b00 332ed7e5 333f7041 3686e0dd 368908ca 370fb9c3 37925666 '
        '37b6ac65 399b3b65 39aeac11 39ea9a83 3a1f8aae 3a6ecf97 3c1e0039 3c1fee6b 3c7e15ea 3ca88fdd 3dcbeb00 3ddb70c1 '
        '3df7caf2 3e3968cf 401aa6e3 43391f49 43953ed0 43e1ad1e 443100b5 455e2794 467c34ae 48afdc2b 48eafb9a 4a1c4664 '
        '4a2fcf42 4b7b7f47 4bd6840d 4c5abd13 4d69085b 4dbe098c 4ddc4266 4f40e754 4fdaffcf 5102f996 5422964f 5451d059 '
        '54771919 54d49497 55c4c8d4 57c01212 5892616f 58fb40e7 592d34ca 59b57ad6 5aa463aa 5b648b16 5be3ce9c 5c2f5494 '
        '5e84e103 5eca8110 5f7a7ff2 5fa616e4 6051acb5 616b21fe 618a9de7 63c3e471 63cae3f7 6486df37 65ae7f43 662b740c '
        '668c0cb1 6692b225 6699f71a 6a44ed28 6a61e222 6be2a9db 6e500d7b 6ead9135 7051558d 7103b31e 718a2a80 719fb00e '
        '73a96a44 7448cff3 74eca17c 7514db66 75e0926e 76a00f73 76a165dc 79d1d913 7a4450da 7ab142e4 7e25f49e 80972bab '
        '80ee053e 80f735c8 80f78d27 8101af18 81661a77 81661c1e 82dd220d 84b33116 869ede8d 8729373f 87e4882e 8840373b '
        '88c0fd5c 892ce0a1 8b174a08 8b9acec0 8c73bf94 8ef51449 8f9a196c 8ff840d6 91d94966 92a71f1c 937ee5f9 95428c34 '
        '955c7672 96ed8f98 97f2de2b 98c24218 999a5a27 9a8c1ea7 9afd6219 9beb95ae 9cf61a5c 9d5dee95 9dbbc29c 9de56553 '
        '9eddda1c 9f3ffa9c a1066645 a1aa3842 a1c16c6f a3e04225 a4076fc3 a5240ea8 a6b26277 a8e71eac a954bfed ab282bf2 '
        'abbcfe26 abc4a13f abce1e81 acb4bb92 ade284b5 aea0fa18 af70b421 b006c861 b17c0ef4 b24271e2 b65909aa b665a0b0 '
        'b6aa696f b8050fab b83aae06 b88e9961 b8ea8d3b ba1cef6c ba856abe baa4e453 bb779357 bb8c2008 bc4e2260 bc824373 '
        'be38daa7 be65c5f7 c09691ac c1b860f4 c1da199e c293d8ff c3158e2c c384f381 c436b133 c4aa5aec c4f6d5ab c5d08076 '
        'c5ffeb3a c71ef02b c7c0deff cc0a6f30 cc2d5c51 cd4ec2e1 cd4fc38f cd79ada2 cf2e8d56 d04509d1 d111be8b d1f52004 '
        'd21496c7 d37fcd7f d38372c4 d4219665 d422149a d4824cab d5e5d282 d63148ca d682d6e1 d6ba2574 d75883f0 d7f329fe '
        'd84e0071 dad24cb7 db30c92f dca0f0a2 dcb24a2a ddad20e7 e1848eaa e1f980ca e3965729 e3acef9d e5ce80ee e63ef435 '
        'e7bbf61b e858d7a9 eb10ff11 ebe7c1e6 ecb4a3a6 ed6a773c ede6c823 ee58c959 ef3b90d7 f026ed50 f0feca86 f11308d5 '
        'f25d0121 f29a2bc6 f4501057 f48e92d0 f5181551 f528ca6c f675c2ba f68e791d f6af86c8 f7f680da fb03dc8d fc3aa043 '
        'fd054569 fd1cd3bd ffeb3647'
    ).split()),
    'liner': frozenset((
        '00513d92 02c4a883 07facf5b 080f388e 083a37e5 10a25d66 137a08b0 142f8c13 1602b813 1bc85a8a 26259c03 2b53f96d '
        '2ca718b3 2d9efe37 2da6d12c 2fcf9bc0 2ffa7d27 30683325 3251fb7b 39f48448 3c4e7249 3e3cbbde 41973f4f 46deb082 '
        '47ec2037 485854ac 4977cf10 5b53f2c8 649dec00 6537869f 699e8f41 6db9a2c6 75a3aaaf 7678a921 7f84fbff 816e7ab7 '
        '84f6ef89 87594e1a 998e97a4 9a225740 9ac0898f 9bd11717 9c4f960e 9fe0e615 a3e50731 a40202e3 a7a24c0d ab3b8b36 '
        'ad17fac6 b74a5ab2 b918b198 b96306c3 c5684601 c7da1211 c81282f2 c86533c5 c92e0406 cac354ed cec5a36c d2f0c8dc '
        'd7ecebfc d863c38c d86bd72a d9059bb1 de493957 e204002a e5ab8abd f10a850f f75d2e20 ffaefe4a'
    ).split()),
    'shadow': frozenset((
        '08b80e5b 09b38f1f 1c74b4a1 218636e4 23ccadfb 259646e4 2706b9b1 2ada498c 2d31a39d 2ff18e1e 3360e279 356550e3 '
        '3e4c48f7 3e72776d 4227ce95 44a295f0 467200bb 46a98246 48f45795 4a1e9bf3 4a23093d 51151de1 5821a41a 58ed26d1 '
        '5be19487 5f6aba8c 5fd48c41 633319db 6572bfd8 6de20c1e 6fb0248c 734f5a71 75e0ccea 75f4be2b 76085fe7 7ae955fd '
        '7bbfec76 8615fffe 8cb18d39 932cb8ab 944fe622 a18db6f1 b2a1b82b b33adb6b b3caa852 b7456602 be0408ea c1f078d6 '
        'c7ce7245 cea96fc5 d0f69da2 d8543405 df88918f e953b897 f3e6dba2 f62cb3ea fa40f036 fc2bf6d6 fc326d59'
    ).split()),
    'tattoo': frozenset((
        '000190a3 00403297 0109c10b 0110a1ac 01d2e4c8 02d4cf07 040d1c87 0549c1c3 05716df1 07da8dbf 08cb20fe 092654dc '
        '0a97c2ec 0af730ce 0b28656f 0bdf3fce 0cf753cf 0e3c5fd2 0e9b09a9 0ec1e14b 113958c3 133c9add 140a88fb 14b89d2b '
        '17ff97ed 1818fbe6 19812e55 1a2cdc9d 1b21b871 1bcdc51b 1cf8baad 1dd3e785 1ee681c7 1ff081f2 20b8f923 2424875c '
        '24698658 24b11e96 24f78e8a 253920d5 25a5dead 25b94275 26555b1b 275ad15f 2814496a 2998a896 29d8dbd6 2aee6a2e '
        '2bae6cc7 2bb49c20 2f565b17 2fdd496a 3044f529 30dddca7 31709869 334cfc3b 33cf2956 33fe9f87 3400e037 345a8b8a '
        '34aa98c3 36a66b99 37044c0d 371375fd 3739fd6a 3c293722 3dd3b171 414a8012 41ccf563 42480960 4363302f 443d3d16 '
        '46db995f 476f286b 4aed6e5b 4c8f3952 4df7bc21 4e3ffbcc 4ea537d8 4fb7de02 5043c97c 50ebaac2 51a8f3d5 52674d9e '
        '5303799e 54798ef3 5559c577 5572c232 56581af8 57b71da3 57df5bb2 5a929246 5aee53d7 5c6f4c45 5c7ebe1c 5cb28d5f '
        '5ee8e8c1 5f53a9b0 5fcc811d 6103f44c 621d2e9a 622d63b7 642e526f 64795cd9 657e2a81 669b299d 6709eccc 67c5e8ec '
        '68bf9ba3 68e57b07 6991e2f3 6ad29a1d 6b1f8d86 6bc8b4de 6e322ee4 6f1bfbe8 716b4f4e 726e7b72 7342541c 73686d32 '
        '7591a980 75e3c4df 75ff48c8 7755c754 77ac6bbc 77b21351 77fd8fd8 7879a499 78a86582 79741add 7981f253 79dc372d '
        '7b37f178 7ce60a58 7e4dc876 80839649 82807f9b 8282e3f3 83d66d10 83f8f8b4 84785d30 867f2787 86b9d900 8791eb35 '
        '885052f0 88933ad6 89668da3 89bda46f 8af5b1f5 8b55e117 8b697af1 8da0e426 8de3b5cf 8e7a9ccd 90b81c9a 90f9f4a5 '
        '93f4d8c7 94d2c1e1 95326503 96aee291 99e94425 9b494b59 9d59a0af 9e1e1cdf 9f222997 9f627e60 a006226a a0dcc7c1 '
        'a122487f a26adf91 a3f70f31 a3fda055 a6f716b3 a7a4ad12 aaa14b02 aaf2d95f ad43fb62 ad6bfe3d ae3753e5 ae90aa05 '
        'aef33238 b0f09df1 b2d4042e b36342ac b39b8ce5 b3ff34f6 b474c20f b513358c b7b42736 b830c696 b87d3659 b9218346 '
        'b974d60e b9cd8587 bb2faf0e bc6a84ad bc82b2b2 bcf64a9c bea0ee11 c196071f c2eb4835 c65a5e07 c6af7552 c9929b18 '
        'cb520e18 cc979f16 ccba6b79 ccf8f0c2 ce2b1d06 ce414c8b cf52e9b0 d1bc6db5 d24e6d74 d31b0ff0 d32168d2 d363d0b7 '
        'd3e38968 d3e81f60 d59cbce1 d5b292a6 d5ed57c6 d61aba31 d6d31e78 d70d5a5d da555838 da8b47c1 db20688a dbcc1e88 '
        'de25b442 de329200 de5b5b5a dfab884d e152c056 e267b179 e2a93f1b e3cb6507 e3cba62b e6c516b0 e7a05f8b e7b74556 '
        'e8fe5a87 ebe7de84 ee2296f2 ef4bfd2c f1ec96fa f31a116b f332afc0 f462cd64 f5f6218d f76153aa f785bdd1 fa9baa09 '
        'fa9d55e8 fb7a152c ffbbf312 fff64253'
    ).split()),
}
# The three skin marks of a woman of the game with freckles on her face and moles on her body (Discord, pekadii). Each is a
# category of its own, so they go in together; what each does alone isn't known. Not a kind of make-up: none replaces another
SKIN = ('bb2a5baa', '66cea497', '70a73b32')
KIND = {kit: kind for kind, kits in KINDS.items() for kit in kits}
